# """
# main.py — Offline Face Memory System
# Stable version
# """

# import cv2
# import threading
# import queue
# import time
# import tkinter as tk
# import numpy as np
# from face.detector import FaceDetector
# from face.embedder import FaceEmbedder
# from face.pose import estimate_pose, pose_is_usable, ALL_POSES, POSE_ORDER
# from face.quality import face_is_usable, crop_face
# from memory.database import (
#     migrate_from_npy,
#     get_all_persons,
#     get_angles_for_person,
#     get_person
# )
# from memory.enrolment import enroll_face, reset_cache
# from memory.tracker import FaceTrackerPool
# from ui.display import FaceSystemUI
# # import numpy as np

# CAMERA_INDEX = 0

# COL_NEW = (0,100,255)
# COL_KNOWN = (0,220,60)
# COL_POSE = (255,200,0)
# COL_SKIP = (80,80,80)
# COL_ANGLES = (0,220,60)
# COL_MISSING = (60,60,60)


# # ─────────────────────────────────────────────
# # Draw helpers
# # ─────────────────────────────────────────────

# def annotate_frame(frame, face, person_id, score, pose, is_new, seen_angles):

#     x1,y1,x2,y2 = map(int, face.bbox)
#     colour = COL_NEW if is_new else COL_KNOWN

#     cv2.rectangle(frame,(x1,y1),(x2,y2),colour,2)

#     person_rec = get_person(person_id)
#     label_name = person_rec["display_name"] if person_rec else person_id

#     label = f"{label_name} {score:.2f}"

#     (tw,th),_ = cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,0.6,2)

#     cv2.rectangle(frame,(x1,y1-th-10),(x1+tw+6,y1),colour,-1)

#     cv2.putText(frame,label,(x1+3,y1-5),
#                 cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,0),2)

#     cv2.putText(frame,f"pose:{pose}",(x1,y2+18),
#                 cv2.FONT_HERSHEY_SIMPLEX,0.5,COL_POSE,1)

#     dot_x=x1
#     dot_y=y2+36

#     for p in POSE_ORDER:
#         col = COL_ANGLES if p in seen_angles else COL_MISSING
#         cv2.circle(frame,(dot_x+8,dot_y),6,col,-1)
#         dot_x+=22


# def annotate_skipped(frame,face,reason):

#     x1,y1,x2,y2 = map(int,face.bbox)

#     cv2.rectangle(frame,(x1,y1),(x2,y2),COL_SKIP,1)

#     cv2.putText(frame,reason,(x1,y1-6),
#                 cv2.FONT_HERSHEY_SIMPLEX,0.4,COL_SKIP,1)


# # ─────────────────────────────────────────────
# # Camera thread
# # ─────────────────────────────────────────────

# def camera_thread(frame_queue,event_queue):

#     print("Loading model...")

#     detector = FaceDetector(ctx_id=-1)
#     embedder = FaceEmbedder(detector.app)

#     migrate_from_npy()
#     reset_cache()

#     tracker = FaceTrackerPool(window=15,iou_threshold=0.35)

#     cap = cv2.VideoCapture(CAMERA_INDEX)

#     if not cap.isOpened():
#         print("Camera not found")
#         frame_queue.put(None)
#         return

#     cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)

#     fps=0
#     prev=time.time()

#     try:

#         while True:

#             try:
#                 if event_queue.get_nowait()=="STOP":
#                     break
#             except queue.Empty:
#                 pass

#             ret, frame = cap.read()

#             if not ret:
#                 time.sleep(0.05)
#                 continue

#             if frame is None:
#                 continue

#             if frame.size == 0:
#                 continue

# # ensure correct type
#             if not isinstance(frame, np.ndarray):
#                 continue

#             now=time.time()
#             fps=0.9*fps+0.1/(now-prev)
#             prev=now
#             frame = frame.copy()
#             faces=detector.detect(frame)

#             info={}

#             for face in faces:

#                 ok,reason=face_is_usable(frame,face)

#                 if not ok:
#                     annotate_skipped(frame,face,reason)
#                     continue

#                 embedding=embedder.get_embedding(frame,face)

#                 if embedding is None:
#                     continue

#                 pose=estimate_pose(face)

#                 if not pose_is_usable(pose):
#                     annotate_skipped(frame,face,"pose bad")
#                     continue


#                 box=tuple(map(int,face.bbox))
#                 tracked_id=tracker.update(box,"temp")

#                 seen_angles=get_angles_for_person(tracked_id)

#                 # skip duplicate pose capture
#                 if pose in seen_angles:
#                     annotate_skipped(frame,face,"pose done")
#                     continue


#                 crop=crop_face(frame,face)

#                 blur=0

#                 if crop is not None:

#                     gray=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)

#                     blur=cv2.Laplacian(gray,cv2.CV_64F).var()


#                 person_id,is_new,score,remaining = enroll_face(
#                     embedding,
#                     frame,
#                     pose,
#                     blur
#                 )

#                 tracker.update(box,person_id)

#                 seen_angles=get_angles_for_person(person_id)

#                 annotate_frame(
#                     frame,
#                     face,
#                     person_id,
#                     score,
#                     pose,
#                     is_new,
#                     seen_angles
#                 )

#                 info={
#                     "person_id":person_id,
#                     "score":score,
#                     "pose":pose,
#                     "is_new":is_new,
#                     "seen_angles":seen_angles,
#                     "remaining_angles":remaining,
#                     "fps":fps
#                 }

#             tracker.expire()

#             if frame_queue.qsize()<3:
#                 frame_queue.put((frame.copy(),info))

#     finally:

#         cap.release()
#         print("camera released")

#         frame_queue.put(None)


# # ─────────────────────────────────────────────
# # Main
# # ─────────────────────────────────────────────

# def main():

#     frame_queue=queue.Queue(maxsize=5)
#     event_queue=queue.Queue()

#     cam_thread=threading.Thread(
#         target=camera_thread,
#         args=(frame_queue,event_queue),
#         daemon=True
#     )

#     cam_thread.start()

#     root=tk.Tk()

#     app=FaceSystemUI(root,frame_queue,event_queue)

#     root.protocol("WM_DELETE_WINDOW",app.on_close)

#     root.mainloop()

#     event_queue.put("STOP")

#     cam_thread.join()


# if __name__=="__main__":
#     main()


"""
main.py — Offline Face Memory System
Stable + UI Enroll Version
"""

import cv2
import threading
import queue
import time
import tkinter as tk
import numpy as np

from face.detector import FaceDetector
from face.embedder import FaceEmbedder
from face.pose import estimate_pose, pose_is_usable, POSE_ORDER
from face.quality import face_is_usable, crop_face

from memory.database import (
    migrate_from_npy,
    get_all_persons,
    get_angles_for_person,
    get_person
)

from memory.enrolment import enroll_face, reset_cache
from memory.tracker import FaceTrackerPool
from ui.display import FaceSystemUI


CAMERA_INDEX = 0


COL_NEW = (0,100,255)
COL_KNOWN = (0,220,60)
COL_POSE = (255,200,0)
COL_SKIP = (80,80,80)
COL_ANGLES = (0,220,60)
COL_MISSING = (60,60,60)


# ─────────────────────────────────────────────
# Draw helpers
# ─────────────────────────────────────────────

def annotate_frame(frame, face, person_id, score, pose, is_new, seen_angles):

    x1,y1,x2,y2 = map(int, face.bbox)

    colour = COL_NEW if is_new else COL_KNOWN

    cv2.rectangle(frame,(x1,y1),(x2,y2),colour,2)

    person_rec = get_person(person_id)
    label_name = person_rec["display_name"] if person_rec else person_id

    label = f"{label_name} {score:.2f}"

    (tw,th),_ = cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,0.6,2)

    cv2.rectangle(frame,(x1,y1-th-10),(x1+tw+6,y1),colour,-1)

    cv2.putText(frame,label,(x1+3,y1-5),
                cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,0),2)

    cv2.putText(frame,f"pose:{pose}",(x1,y2+18),
                cv2.FONT_HERSHEY_SIMPLEX,0.5,COL_POSE,1)

    dot_x=x1
    dot_y=y2+36

    for p in POSE_ORDER:

        col = COL_ANGLES if p in seen_angles else COL_MISSING

        cv2.circle(frame,(dot_x+8,dot_y),6,col,-1)

        dot_x += 22


def annotate_skipped(frame,face,reason):

    x1,y1,x2,y2 = map(int,face.bbox)

    cv2.rectangle(frame,(x1,y1),(x2,y2),COL_SKIP,1)

    cv2.putText(frame,reason,(x1,y1-6),
                cv2.FONT_HERSHEY_SIMPLEX,0.4,COL_SKIP,1)



# ─────────────────────────────────────────────
# Camera thread
# ─────────────────────────────────────────────

def camera_thread(frame_queue,event_queue):

    print("Loading model...")

    detector = FaceDetector(ctx_id=-1)
    embedder = FaceEmbedder(detector.app)

    migrate_from_npy()
    reset_cache()

    tracker = FaceTrackerPool(window=15,iou_threshold=0.35)

    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():

        print("Camera not found")

        frame_queue.put(None)

        return


    cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)

    fps=0
    prev=time.time()

    current_enroll_name = None


    try:

        while True:


            # ─── check UI commands ───

            try:

                cmd = event_queue.get_nowait()

                if cmd == "STOP":
                    break

                if isinstance(cmd,dict) and cmd.get("cmd")=="ENROLL":

                    current_enroll_name = cmd.get("name")

                    print(f"[ENROLL MODE] {current_enroll_name}")

            except queue.Empty:
                pass



            ret,frame = cap.read()

            if not ret:
                time.sleep(0.05)
                continue

            if frame is None:
                continue

            if frame.size==0:
                continue

            if not isinstance(frame,np.ndarray):
                continue


            frame = frame.copy()


            now=time.time()

            fps = 0.9*fps + 0.1/(now-prev)

            prev = now


            faces = detector.detect(frame)

            info = {}


            for face in faces:


                ok,reason = face_is_usable(frame,face)

                if not ok:

                    annotate_skipped(frame,face,reason)

                    continue


                embedding = embedder.get_embedding(frame,face)

                if embedding is None:
                    continue


                pose = estimate_pose(face)

                if not pose_is_usable(pose):

                    annotate_skipped(frame,face,"pose bad")

                    continue


                box = tuple(map(int,face.bbox))

                tracked_id = tracker.update(box,"temp")

                seen_angles = get_angles_for_person(tracked_id)


                crop = crop_face(frame,face)

                blur = 0

                if crop is not None:

                    gray = cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)

                    blur = cv2.Laplacian(gray,cv2.CV_64F).var()


                person_id,is_new,score,remaining = enroll_face(

                    embedding,
                    frame,
                    pose,
                    blur,
                    name=current_enroll_name
                )


                tracker.update(box,person_id)

                seen_angles = get_angles_for_person(person_id)


                annotate_frame(

                    frame,
                    face,
                    person_id,
                    score,
                    pose,
                    is_new,
                    seen_angles

                )


                if current_enroll_name and len(remaining)==0:

                    print(f"[ENROLL COMPLETE] {current_enroll_name}")

                    current_enroll_name=None


                info = {

                    "person_id":person_id,
                    "score":score,
                    "pose":pose,
                    "is_new":is_new,
                    "seen_angles":seen_angles,
                    "remaining_angles":remaining,
                    "fps":fps,
                    "db_count":len(get_all_persons())

                }


            tracker.expire()


            if frame_queue.qsize()<3:

                frame_queue.put((frame.copy(),info))


    finally:

        cap.release()

        print("camera released")

        frame_queue.put(None)


def _upload_face_image(self):

    path = filedialog.askopenfilename(
        title="Select Face Image",
        filetypes=[("Image Files", "*.jpg *.jpeg *.png")]
    )

    if not path:
        return

    name = simpledialog.askstring(
        "Enter Name",
        "Enter person's name:"
    )

    if not name:
        return

    name = name.strip().replace(" ", "_")

    import cv2
    from face.detector import FaceDetector
    from face.embedder import FaceEmbedder
    from memory.database import register_person, add_embedding

    img = cv2.imread(path)

    detector = FaceDetector(ctx_id=-1)
    embedder = FaceEmbedder(detector.app)

    faces = detector.detect(img)

    if not faces:
        messagebox.showerror("Error", "No face detected in image.")
        return

    face = faces[0]

    embedding = embedder.get_embedding(img, face)

    if embedding is None:
        messagebox.showerror("Error", "Could not extract face embedding.")
        return

    register_person(name)

    add_embedding(name, "front", embedding)

    reset_cache()

    self._refresh_person_list()

    messagebox.showinfo("Success", f"{name} added successfully.")
# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():

    frame_queue = queue.Queue(maxsize=5)

    event_queue = queue.Queue()


    cam_thread = threading.Thread(

        target=camera_thread,
        args=(frame_queue,event_queue),
        daemon=True

    )


    cam_thread.start()


    root = tk.Tk()

    app = FaceSystemUI(root,frame_queue,event_queue)

    root.protocol("WM_DELETE_WINDOW",app.on_close)


    root.mainloop()


    event_queue.put("STOP")

    cam_thread.join()



if __name__=="__main__":

    main()