import cv2
import numpy as np
import mediapipe as mp
from collections import Counter, defaultdict
from datetime import datetime
from deepface import DeepFace
from .db import supabase

# Initialize Mediapipe solutions
mp_pose = mp.solutions.pose
mp_face_mesh = mp.solutions.face_mesh
pose_processor = mp_pose.Pose(static_image_mode=True, min_detection_confidence=0.5)
face_mesh_processor = mp_face_mesh.FaceMesh(static_image_mode=True, min_detection_confidence=0.5)

def majority_vote(items):
    data = [i for i in items if i is not None]
    if not data: return "Unknown"
    return Counter(data).most_common(1)[0][0]

def average(items):
    data = [i for i in items if i is not None and isinstance(i, (int, float))]
    if not data: return 0.0
    return round(sum(data) / len(data), 4)

async def analyze_frame(frame_file):
    """Analyzes a single frame and extracts all required features with high accuracy."""
    contents = await frame_file.read()
    await frame_file.seek(0)
    
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return None
    
    # Preprocessing for DeepFace (as per Rule 2/3)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    res = {
        "emotion": "Unknown",
        "emotion_confidence": 0.0,
        "mouth_open": False,
        "eyebrow_raise": False,
        "jaw_clench_score": 0.0,
        "jaw_tension": "Unknown",
        "slouch_score": 0.0,
        "head_tilt_angle": 0.0,
        "shoulder_alignment_diff": 0.0,
        "spine_curve_ratio": 1.0,
        "pose_confidence": 0.0,
        "posture_quality": "Unknown",
        "overall_stress": "Low"
    }
    
    # --- DeepFace for Emotion (Quick Scan Mode) ---
    try:
        # DeepFace expects BGR for most backends when passing numpy array
        objs = DeepFace.analyze(
            img, 
            actions=['emotion'], 
            enforce_detection=False,
            detector_backend='opencv', 
            silent=True
        )
        if objs:
            emo_results = objs[0].get('emotion', {})
            dominant = objs[0].get('dominant_emotion', 'neutral')
            conf = emo_results.get(dominant, 0.0) / 100.0
            
            res["emotion"] = dominant
            res["emotion_confidence"] = conf
    except Exception as e:
        print(f"DeepFace error: {e}")
        pass

    # --- Mediapipe Pose (Posture) ---
    pose_results = pose_processor.process(img_rgb)
    if pose_results.pose_landmarks:
        landmarks = pose_results.pose_landmarks.landmark
        
        # Check if key landmarks are visible enough
        if landmarks[mp_pose.PoseLandmark.NOSE].visibility > 0.5:
            l_sh = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER]
            r_sh = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER]
            l_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP]
            r_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP]
            nose = landmarks[mp_pose.PoseLandmark.NOSE]
            
            res["pose_confidence"] = landmarks[0].visibility
            res["shoulder_alignment_diff"] = abs(l_sh.y - r_sh.y)
            
            # Slouch score (dynamic vertical offset)
            mid_sh_y = (l_sh.y + r_sh.y) / 2
            res["slouch_score"] = abs(nose.y - mid_sh_y)
            
            # Spine curve ratio (alignment based)
            res["spine_curve_ratio"] = max(0.0, 1.0 - (res["shoulder_alignment_diff"] * 5))
            
            res["posture_quality"] = "Poor" if res["slouch_score"] < 0.1 else ("Fair" if res["slouch_score"] < 0.15 else "Good")
        else:
            res["posture_quality"] = "Unknown (Face not clear)"

    # --- Mediapipe Face Mesh (Biometric Details) ---
    face_results = face_mesh_processor.process(img_rgb)
    if face_results.multi_face_landmarks:
        f_landmarks = face_results.multi_face_landmarks[0].landmark
        
        # Head Tilt
        l_eye = f_landmarks[33]
        r_eye = f_landmarks[263]
        res["head_tilt_angle"] = np.degrees(np.arctan2(r_eye.y - l_eye.y, r_eye.x - l_eye.x))
        
        # Jaw & Mouth (Dynamic)
        top_face = f_landmarks[10]
        bot_face = f_landmarks[152]
        face_h = abs(top_face.y - bot_face.y)
        
        u_lip = f_landmarks[13]
        l_lip = f_landmarks[14]
        lip_gap = abs(u_lip.y - l_lip.y) / face_h
        res["mouth_open"] = lip_gap > 0.05
        
        # Jaw tension
        res["jaw_clench_score"] = max(0.0, 1.0 - (lip_gap * 15))
        res["jaw_tension"] = "High" if res["jaw_clench_score"] > 0.85 else ("Medium" if res["jaw_clench_score"] > 0.6 else "Low")
        
        # Eyebrow Positioning
        l_brow = f_landmarks[70]
        l_eye_top = f_landmarks[159]
        brow_dist = abs(l_brow.y - l_eye_top.y) / face_h
        res["eyebrow_raise"] = brow_dist > 0.11
    else:
        if res["jaw_tension"] == "Unknown":
            res["jaw_tension"] = "Unknown (Face mesh failed)"

    # Stress Calculation logic (Rule 5)
    pts = 0
    if res["emotion"] in ["angry", "fearful", "sad"]: pts += 2
    if res["jaw_tension"] == "High": pts += 1
    if res["eyebrow_raise"]: pts += 0.5
    if res["posture_quality"] == "Poor": pts += 1.5
    if abs(res["head_tilt_angle"]) > 15: pts += 0.5
    
    res["overall_stress"] = "High" if pts >= 3 else ("Moderate" if pts >= 1.5 else "Low")
    
    return res

import asyncio

async def process_stress_scan(email: str, images: list):
    """Aggregates analysis from 3 frames with weighted confidence and saves to Supabase.
    Uses parallel processing to maintain a <5s total scan time.
    """
    if len(images) != 3:
        raise ValueError("Exactly 3 frames required")

    # Run AI analysis for all 3 frames in parallel
    tasks = [analyze_frame(img_file) for img_file in images]
    frame_results = await asyncio.gather(*tasks)
    
    # Filter out failed analyses
    frame_results = [r for r in frame_results if r is not None]

    if len(frame_results) < 3:
        raise ValueError("AI analysis failed: Could not detect valid features in 3 frames simultaneously")

    # Weighted Emotion Aggregation (Rule 3)
    votes = defaultdict(float)
    for r in frame_results:
        votes[r["emotion"]] += r["emotion_confidence"]
    final_emotion = max(votes, key=votes.get)

    # Aggregated Result
    final_analysis = {
        "email": email,
        "emotion": final_emotion,
        "emotion_confidence": average([r["emotion_confidence"] for r in frame_results]),
        "mouth_open": majority_vote([r["mouth_open"] for r in frame_results]),
        "eyebrow_raise": majority_vote([r["eyebrow_raise"] for r in frame_results]),
        "jaw_clench_score": average([r["jaw_clench_score"] for r in frame_results]),
        "jaw_tension": majority_vote([r["jaw_tension"] for r in frame_results]),
        "slouch_score": average([r["slouch_score"] for r in frame_results]),
        "head_tilt_angle": average([r["head_tilt_angle"] for r in frame_results]),
        "shoulder_alignment_diff": average([r["shoulder_alignment_diff"] for r in frame_results]),
        "spine_curve_ratio": average([r["spine_curve_ratio"] for r in frame_results]),
        "pose_confidence": average([r["pose_confidence"] for r in frame_results]),
        "posture_quality": majority_vote([r["posture_quality"] for r in frame_results]),
        "overall_stress": majority_vote([r["overall_stress"] for r in frame_results]),
        "scanned_at": datetime.utcnow().isoformat()
    }

    # Prepare for Database (Rule 6)
    db_data = {k: v for k, v in final_analysis.items()}
    # Convert bool/float for Supabase
    db_data["emotion_confidence"] = float(db_data["emotion_confidence"])
    db_data["jaw_clench_score"] = float(db_data["jaw_clench_score"])
    db_data["slouch_score"] = float(db_data["slouch_score"])
    db_data["head_tilt_angle"] = float(db_data["head_tilt_angle"])
    db_data["shoulder_alignment_diff"] = float(db_data["shoulder_alignment_diff"])
    db_data["spine_curve_ratio"] = float(db_data["spine_curve_ratio"])
    db_data["pose_confidence"] = float(db_data["pose_confidence"])

    # Final Insertion
    supabase.table("stress_scans").insert(db_data).execute()

    return final_analysis

async def get_latest_stress_scan(email: str):
    res = supabase.table("stress_scans").select("*").eq("email", email).order("scanned_at", desc=True).limit(1).execute()
    return res.data[0] if res.data else None

async def get_all_stress_scans(email: str, limit: int = 5):
    res = supabase.table("stress_scans").select("*").eq("email", email).order("scanned_at", desc=True).limit(limit).execute()
    return res.data
