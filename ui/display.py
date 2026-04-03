
# """
# ui/display.py
# Full GUI for the Offline Face Memory System
# """

# import tkinter as tk
# from tkinter import ttk, messagebox, simpledialog
# import queue
# import os
# import cv2
# import numpy as np
# from PIL import Image, ImageTk

# from face.pose import ALL_POSES, POSE_ORDER
# from memory.database import (
#     get_all_persons, get_angles_for_person,
#     rename_person_db, delete_person_db, clear_all_db,
# )
# from memory.enrolment import reset_cache


# BG_DARK="#0f1117"
# BG_PANEL="#1a1d27"
# BG_CARD="#22263a"
# BG_CARD2="#2a2f47"

# ACCENT="#4f6ef7"
# ACCENT2="#00d2ff"
# GREEN="#00e676"
# ORANGE="#ff9800"
# RED="#ff5252"

# WHITE="#ffffff"
# GRAY="#8892b0"

# FONT_TITLE=("Segoe UI",22,"bold")
# FONT_HEAD=("Segoe UI",13,"bold")
# FONT_BODY=("Segoe UI",11)
# FONT_SMALL=("Segoe UI",9)
# FONT_MONO=("Consolas",10)

# CAMERA_W=720
# CAMERA_H=480


# POSE_ICONS={
# "front":"⬤",
# "left":"◀",
# "right":"▶",
# "up":"▲",
# "down":"▼"
# }


# POSE_HINTS={
# "front":"Look straight",
# "left":"Turn LEFT",
# "right":"Turn RIGHT",
# "up":"Look UP",
# "down":"Look DOWN"
# }



# class FaceSystemUI:

#     def __init__(self,root,frame_queue,event_queue):

#         self.root=root
#         self.frame_queue=frame_queue
#         self.event_queue=event_queue

#         self._running=True

#         self.current_person=tk.StringVar(value="—")
#         self.current_score=tk.StringVar(value="—")
#         self.current_pose=tk.StringVar(value="—")

#         self.fps_var=tk.StringVar(value="FPS: —")
#         self.db_count_var=tk.StringVar(value="DB: 0 persons")
#         self.status_var=tk.StringVar(value="Initialising…")

#         self.hint_var=tk.StringVar(value="")

#         # NEW: name entry variable
#         self.name_var=tk.StringVar()

#         self._build_ui()
#         self._poll_frame()
#         self._refresh_person_list()


#     def _build_ui(self):

#         self.root.title("Offline Face Memory System")
#         self.root.configure(bg=BG_DARK)

#         self._build_header()
#         self._build_body()
#         self._build_statusbar()


#     def _build_header(self):

#         hdr=tk.Frame(self.root,bg=BG_PANEL,pady=10)
#         hdr.pack(fill=tk.X)

#         tk.Label(
#             hdr,
#             text="Offline Face Memory System",
#             font=FONT_TITLE,
#             bg=BG_PANEL,
#             fg=WHITE
#         ).pack(side=tk.LEFT,padx=20)

#         self.status_badge=tk.Label(
#             hdr,
#             text="● STARTING",
#             font=("Segoe UI",11,"bold"),
#             bg=BG_PANEL,
#             fg=ORANGE
#         )

#         self.status_badge.pack(side=tk.RIGHT,padx=20)


#     def _build_body(self):

#         body=tk.Frame(self.root,bg=BG_DARK)
#         body.pack(fill=tk.BOTH,expand=True)

#         cam_frame=tk.Frame(body,bg=BG_DARK,padx=8,pady=8)
#         cam_frame.pack(side=tk.LEFT)

#         self.cam_label=tk.Label(
#             cam_frame,
#             bg="#000",
#             width=CAMERA_W,
#             height=CAMERA_H
#         )

#         self.cam_label.pack()

#         self.hint_label=tk.Label(
#             cam_frame,
#             textvariable=self.hint_var,
#             font=("Segoe UI",11,"bold"),
#             bg=BG_DARK,
#             fg=ACCENT2
#         )

#         self.hint_label.pack()


#         panel=tk.Frame(body,bg=BG_DARK,width=340)
#         panel.pack(side=tk.RIGHT,fill=tk.Y)


#         self._build_detection_card(panel)
#         self._build_angle_card(panel)
#         self._build_enroll_card(panel)   # NEW
#         self._build_persons_card(panel)
#         self._build_controls_card(panel)


#     def _card(self,parent,title):

#         outer=tk.Frame(parent,bg=BG_CARD,pady=2)
#         outer.pack(fill=tk.X,pady=6)

#         tk.Label(
#             outer,
#             text=title.upper(),
#             font=("Segoe UI",8,"bold"),
#             bg=BG_CARD,
#             fg=GRAY,
#             padx=10,
#             pady=4
#         ).pack(anchor=tk.W)

#         inner=tk.Frame(outer,bg=BG_CARD,padx=10,pady=8)
#         inner.pack(fill=tk.X)

#         return inner


#     def _build_detection_card(self,parent):

#         inner=self._card(parent,"Current Detection")

#         row=tk.Frame(inner,bg=BG_CARD)
#         row.pack(fill=tk.X)

#         tk.Label(row,text="Person",bg=BG_CARD,fg=GRAY).pack(side=tk.LEFT)

#         tk.Label(row,textvariable=self.current_person,bg=BG_CARD,fg=GREEN,font=FONT_HEAD).pack(side=tk.RIGHT)


#         row=tk.Frame(inner,bg=BG_CARD)
#         row.pack(fill=tk.X)

#         tk.Label(row,text="Similarity",bg=BG_CARD,fg=GRAY).pack(side=tk.LEFT)

#         tk.Label(row,textvariable=self.current_score,bg=BG_CARD,fg=ACCENT2).pack(side=tk.RIGHT)


#         row=tk.Frame(inner,bg=BG_CARD)
#         row.pack(fill=tk.X)

#         tk.Label(row,text="Pose",bg=BG_CARD,fg=GRAY).pack(side=tk.LEFT)

#         tk.Label(row,textvariable=self.current_pose,bg=BG_CARD,fg=WHITE).pack(side=tk.RIGHT)



#     def _build_angle_card(self,parent):

#         inner=self._card(parent,"Angle Coverage")

#         self._angle_dots={}

#         for pose in POSE_ORDER:

#             lbl=tk.Label(
#                 inner,
#                 text=POSE_ICONS[pose]+" "+pose,
#                 bg=BG_CARD,
#                 fg="#333355",
#                 font=("Segoe UI",11)
#             )

#             lbl.pack(anchor=tk.W)

#             self._angle_dots[pose]=lbl


#     # NEW ENROLL SECTION
#     def _build_enroll_card(self,parent):

#         inner=self._card(parent,"Enroll New Person")

#         tk.Label(
#             inner,
#             text="Enter Name",
#             bg=BG_CARD,
#             fg=WHITE
#         ).pack(anchor=tk.W)

#         self.name_entry=tk.Entry(
#             inner,
#             textvariable=self.name_var
#         )

#         self.name_entry.pack(fill=tk.X,pady=4)

#         tk.Button(
#             inner,
#             text="Enroll Person",
#             bg=ACCENT,
#             fg=WHITE,
#             command=self._send_enroll
#         ).pack(fill=tk.X)


#     def _send_enroll(self):

#         name=self.name_var.get().strip()

#         if name=="":
#             messagebox.showwarning("Name required","Enter name first")
#             return

#         self.event_queue.put({"cmd":"ENROLL","name":name})


#     def _build_persons_card(self,parent):

#         inner=self._card(parent,"Known Persons")

#         self.person_listbox=tk.Listbox(
#             inner,
#             bg=BG_CARD2,
#             fg=WHITE
#         )

#         self.person_listbox.pack(fill=tk.X)


#     def _build_controls_card(self,parent):

#         inner=self._card(parent,"Controls")

#         tk.Button(inner,text="Clear Database",command=self._clear_db).pack(fill=tk.X)


#     def _build_statusbar(self):

#         bar=tk.Frame(self.root,bg=BG_PANEL,pady=5)
#         bar.pack(fill=tk.X)

#         tk.Label(bar,textvariable=self.fps_var,bg=BG_PANEL,fg=GRAY).pack(side=tk.LEFT,padx=16)
#         tk.Label(bar,textvariable=self.db_count_var,bg=BG_PANEL,fg=GRAY).pack(side=tk.LEFT,padx=16)
#         tk.Label(bar,textvariable=self.status_var,bg=BG_PANEL,fg=GRAY).pack(side=tk.RIGHT,padx=16)



#     def _poll_frame(self):

#         try:

#             frame,info=self.frame_queue.get_nowait()

#             self._update_camera(frame)
#             self._update_detection_panel(info)

#         except queue.Empty:
#             pass

#         if self._running:
#             self.root.after(15,self._poll_frame)



#     def _update_camera(self,frame):

#         frame_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)

#         img=ImageTk.PhotoImage(Image.fromarray(frame_rgb))

#         self.cam_label.config(image=img)
#         self.cam_label.image=img



#     def _update_detection_panel(self,info):

#         if not info:
#             return

#         self.current_person.set(info.get("person_id","—"))
#         self.current_score.set(str(info.get("score","—")))
#         self.current_pose.set(info.get("pose","—"))

#         seen=info.get("seen_angles",set())

#         for p in POSE_ORDER:

#             if p in seen:
#                 self._angle_dots[p].config(fg=GREEN)
#             else:
#                 self._angle_dots[p].config(fg="#333355")


#     def _refresh_person_list(self):

#         self.person_listbox.delete(0,tk.END)

#         persons=get_all_persons()

#         for p in persons:
#             self.person_listbox.insert(tk.END,p["person_id"])


#     def _clear_db(self):

#         clear_all_db()
#         reset_cache()
#         self._refresh_person_list()


#     def on_close(self):

#         self._running=False
#         self.event_queue.put("STOP")
#         self.root.destroy()

"""
ui/display.py
Full GUI for the Offline Face Memory System
"""

import tkinter as tk
from tkinter import messagebox, filedialog
import queue
import cv2
import numpy as np
from PIL import Image, ImageTk

from face.pose import ALL_POSES, POSE_ORDER
from memory.database import (
    get_all_persons,
    get_angles_for_person,
    clear_all_db,
    register_person,
    add_embedding
)
from memory.enrolment import reset_cache
from face.detector import FaceDetector
from face.embedder import FaceEmbedder


BG_DARK="#0f1117"
BG_PANEL="#1a1d27"
BG_CARD="#22263a"
BG_CARD2="#2a2f47"

ACCENT="#4f6ef7"
ACCENT2="#00d2ff"
GREEN="#00e676"
ORANGE="#ff9800"
RED="#ff5252"

WHITE="#ffffff"
GRAY="#8892b0"

FONT_TITLE=("Segoe UI",22,"bold")
FONT_HEAD=("Segoe UI",13,"bold")
FONT_BODY=("Segoe UI",11)

CAMERA_W=720
CAMERA_H=480


POSE_ICONS={
"front":"⬤",
"left":"◀",
"right":"▶",
"up":"▲",
"down":"▼"
}


class FaceSystemUI:

    def __init__(self,root,frame_queue,event_queue):

        self.root=root
        self.frame_queue=frame_queue
        self.event_queue=event_queue

        self._running=True

        self.current_person=tk.StringVar(value="—")
        self.current_score=tk.StringVar(value="—")
        self.current_pose=tk.StringVar(value="—")

        self.fps_var=tk.StringVar(value="FPS: —")
        self.db_count_var=tk.StringVar(value="DB: 0 persons")

        self.name_var=tk.StringVar()

        self.detector = FaceDetector(ctx_id=-1)
        self.embedder = FaceEmbedder(self.detector.app)

        self._build_ui()
        self._poll_frame()
        self._refresh_person_list()


    # UI layout
    def _build_ui(self):

        self.root.title("Offline Face Memory System")
        self.root.configure(bg=BG_DARK)

        self._build_header()
        self._build_body()
        self._build_statusbar()


    def _build_header(self):

        hdr=tk.Frame(self.root,bg=BG_PANEL,pady=10)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr,
            text="Offline Face Memory System",
            font=FONT_TITLE,
            bg=BG_PANEL,
            fg=WHITE
        ).pack(side=tk.LEFT,padx=20)


    def _build_body(self):

        body=tk.Frame(self.root,bg=BG_DARK)
        body.pack(fill=tk.BOTH,expand=True)

        cam_frame=tk.Frame(body,bg=BG_DARK,padx=8,pady=8)
        cam_frame.pack(side=tk.LEFT)

        self.cam_label=tk.Label(
            cam_frame,
            bg="#000",
            width=CAMERA_W,
            height=CAMERA_H
        )

        self.cam_label.pack()

        panel=tk.Frame(body,bg=BG_DARK,width=340)
        panel.pack(side=tk.RIGHT,fill=tk.Y)

        self._build_detection_card(panel)
        self._build_angle_card(panel)
        self._build_enroll_card(panel)
        self._build_persons_card(panel)
        self._build_controls_card(panel)


    def _card(self,parent,title):

        outer=tk.Frame(parent,bg=BG_CARD,pady=2)
        outer.pack(fill=tk.X,pady=6)

        tk.Label(
            outer,
            text=title.upper(),
            bg=BG_CARD,
            fg=GRAY,
            padx=10,
            pady=4
        ).pack(anchor=tk.W)

        inner=tk.Frame(outer,bg=BG_CARD,padx=10,pady=8)
        inner.pack(fill=tk.X)

        return inner


    def _build_detection_card(self,parent):

        inner=self._card(parent,"Current Detection")

        tk.Label(inner,text="Person",bg=BG_CARD,fg=GRAY).pack(anchor=tk.W)
        tk.Label(inner,textvariable=self.current_person,bg=BG_CARD,fg=GREEN,font=FONT_HEAD).pack(anchor=tk.W)

        tk.Label(inner,text="Similarity",bg=BG_CARD,fg=GRAY).pack(anchor=tk.W)
        tk.Label(inner,textvariable=self.current_score,bg=BG_CARD,fg=ACCENT2).pack(anchor=tk.W)

        tk.Label(inner,text="Pose",bg=BG_CARD,fg=GRAY).pack(anchor=tk.W)
        tk.Label(inner,textvariable=self.current_pose,bg=BG_CARD,fg=WHITE).pack(anchor=tk.W)


    def _build_angle_card(self,parent):

        inner=self._card(parent,"Angle Coverage")

        self._angle_dots={}

        for pose in POSE_ORDER:

            lbl=tk.Label(
                inner,
                text=POSE_ICONS[pose]+" "+pose,
                bg=BG_CARD,
                fg="#333355"
            )

            lbl.pack(anchor=tk.W)

            self._angle_dots[pose]=lbl


    # Enrollment UI
    def _build_enroll_card(self,parent):

        inner=self._card(parent,"Enroll Person")

        tk.Entry(inner,textvariable=self.name_var).pack(fill=tk.X,pady=4)

        tk.Button(
            inner,
            text="Enroll Using Camera",
            bg=ACCENT,
            fg=WHITE,
            command=self._send_enroll
        ).pack(fill=tk.X,pady=2)

        tk.Button(
            inner,
            text="Upload Face Image",
            bg=ACCENT2,
            fg="black",
            command=self._upload_image
        ).pack(fill=tk.X)


    def _send_enroll(self):

        name=self.name_var.get().strip()

        if name=="":
            messagebox.showwarning("Name required","Enter name first")
            return

        self.event_queue.put({"cmd":"ENROLL","name":name})


    # Upload face image feature
    def _upload_image(self):

        path=filedialog.askopenfilename(
            filetypes=[("Image Files","*.jpg *.png *.jpeg")]
        )

        if not path:
            return

        name=self.name_var.get().strip()

        if name=="":
            messagebox.showwarning("Name required","Enter name first")
            return

        img=cv2.imread(path)

        faces=self.detector.detect(img)

        if not faces:
            messagebox.showerror("Error","No face detected")
            return

        face=faces[0]

        embedding=self.embedder.get_embedding(img,face)

        register_person(name)

        add_embedding(name,"front",embedding)

        reset_cache()

        self._refresh_person_list()

        messagebox.showinfo("Success","Person added successfully")


    def _build_persons_card(self,parent):

        inner=self._card(parent,"Known Persons")

        self.person_listbox=tk.Listbox(
            inner,
            bg=BG_CARD2,
            fg=WHITE
        )

        self.person_listbox.pack(fill=tk.X)


    def _build_controls_card(self,parent):

        inner=self._card(parent,"Controls")

        tk.Button(
            inner,
            text="Clear Database",
            command=self._clear_db
        ).pack(fill=tk.X)


    def _build_statusbar(self):

        bar=tk.Frame(self.root,bg=BG_PANEL,pady=5)
        bar.pack(fill=tk.X)

        tk.Label(bar,textvariable=self.fps_var,bg=BG_PANEL,fg=GRAY).pack(side=tk.LEFT,padx=16)
        tk.Label(bar,textvariable=self.db_count_var,bg=BG_PANEL,fg=GRAY).pack(side=tk.LEFT,padx=16)


    # Frame polling
    def _poll_frame(self):

        try:

            item=self.frame_queue.get_nowait()

            if item is None:
                return

            frame,info=item

            self._update_camera(frame)
            self._update_detection_panel(info)

        except queue.Empty:
            pass

        if self._running:
            self.root.after(15,self._poll_frame)


    def _update_camera(self,frame):

        frame_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)

        h,w=frame_rgb.shape[:2]

        scale=min(CAMERA_W/w,CAMERA_H/h)

        new_w=int(w*scale)
        new_h=int(h*scale)

        resized=cv2.resize(frame_rgb,(new_w,new_h))

        canvas=np.zeros((CAMERA_H,CAMERA_W,3),dtype=np.uint8)

        y_off=(CAMERA_H-new_h)//2
        x_off=(CAMERA_W-new_w)//2

        canvas[y_off:y_off+new_h,x_off:x_off+new_w]=resized

        img=ImageTk.PhotoImage(Image.fromarray(canvas))

        self.cam_label.config(image=img)
        self.cam_label.image=img


    def _update_detection_panel(self,info):

        if not info:
            return

        self.current_person.set(info.get("person_id","—"))
        self.current_score.set(str(info.get("score","—")))
        self.current_pose.set(info.get("pose","—"))

        seen=info.get("seen_angles",set())

        for p in POSE_ORDER:

            if p in seen:
                self._angle_dots[p].config(fg=GREEN)
            else:
                self._angle_dots[p].config(fg="#333355")


    def _refresh_person_list(self):

        self.person_listbox.delete(0,tk.END)

        persons=get_all_persons()

        for p in persons:
            self.person_listbox.insert(tk.END,p["person_id"])

        self.db_count_var.set(f"DB: {len(persons)} persons")


    def _clear_db(self):

        clear_all_db()
        reset_cache()
        self._refresh_person_list()


    def on_close(self):

        self._running=False
        self.event_queue.put("STOP")
        self.root.destroy()