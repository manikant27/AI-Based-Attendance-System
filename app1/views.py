import os
import csv
import base64
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.conf import settings

import cv2
import numpy as np
import base64
import json
import os
from datetime import date
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render




student_images = []

def index(request):
    section_file = os.path.join(settings.MEDIA_ROOT, "section.csv")

    sections = []
    with open(section_file, "r") as f:
        reader = csv.reader(f)
        for row in reader:
            sections.append(row[0])

    if request.method == "POST":
        email = request.POST["email"]
        name = request.POST["name"]
        roll = request.POST["roll"]
        section = request.POST["section"]

        record_file = os.path.join(settings.MEDIA_ROOT, "records.csv")

        # check duplicate email
        with open(record_file, "r") as f:
            if email in f.read():
                return JsonResponse({"message":"Student already registered"})

        # generate student id
        student_id = 101
        if os.path.exists(record_file):
            with open(record_file, "r") as f:
                student_id += sum(1 for row in f)

        # write record
        with open(record_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([student_id, email, name, roll, section])

        # create dataset folder
        dataset_path = os.path.join(settings.MEDIA_ROOT, "datasets", str(student_id))
        os.makedirs(dataset_path)

        # save images
        for i, img in enumerate(student_images):
            img_path = os.path.join(dataset_path, f"{i}.png")
            with open(img_path, "wb") as f:
                f.write(base64.b64decode(img.split(',')[1]))

        # create student csv
        stu_csv = os.path.join(settings.MEDIA_ROOT, "stu_record", f"{student_id}.csv")
        open(stu_csv, "w").close()

        student_images.clear()
        return redirect("index")

    return render(request, "index.html", {"sections": sections})


def save_image(request):
    import json
    data = json.loads(request.body)
    student_images.append(data["image"])
    return JsonResponse({"status":"saved"})


from .model import train_face_model

def train_model(request):

    success = train_face_model()

    if success:
        return JsonResponse({"message": "Model Trained Successfully ✅"})
    else:
        return JsonResponse({"message": "No Faces Found ❌"})



# 2nd part
def mark_face(request):
    return render(request, "mark_face.html")

def recognize_face(request):

    data = json.loads(request.body)
    image_data = data["image"]

    img_bytes = base64.b64decode(image_data.split(',')[1])
    np_arr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_detector = cv2.CascadeClassifier(cascade_path)

    model_path = os.path.join(settings.MEDIA_ROOT, "face_trained_model.yml")

    if not os.path.exists(model_path):
        return JsonResponse({"message": "Model Not Trained ❌"})

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(model_path)

    faces = face_detector.detectMultiScale(gray, 1.1, 4)

    for (x, y, w, h) in faces:

        face = gray[y:y+h, x:x+w]
        student_id, confidence = recognizer.predict(face)

        if confidence < 80:   # lower is better match

            today = str(date.today())
            student_csv = os.path.join(settings.MEDIA_ROOT, "stu_record", f"{student_id}.csv")

            if not os.path.exists(student_csv):
                return JsonResponse({"message": "Student Record Missing ❌"})

            with open(student_csv, "r") as f:
                if today in f.read():
                    return JsonResponse({"message": "Already Marked Today ✅"})

            with open(student_csv, "a") as f:
                f.write(f"{today},Present\n")

            return JsonResponse({"message": "Attendance Marked ✅"})

        else:
            return JsonResponse({"message": "Unauthorized Access ❌"})

    return JsonResponse({"message": "No Face Detected"})


# 3ad part
import csv
import os
from datetime import date
from django.shortcuts import render
from django.conf import settings



def manual_attendance(request):

    import csv
    import os
    from datetime import date
    from django.conf import settings

    section_file = os.path.join(settings.MEDIA_ROOT, "section.csv")
    record_file = os.path.join(settings.MEDIA_ROOT, "records.csv")

    sections = []
    selected_section = None
    today = str(date.today())

    # Load Sections
    with open(section_file, "r") as f:
        reader = csv.reader(f)
        for row in reader:
            sections.append(row[0])

    students = []
    present_count = 0
    absent_count = 0

    if request.method == "POST":

        selected_section = request.POST.get("section")
        action = request.POST.get("action")

        # 🔥 STEP 1: If Mark Button Clicked → Update CSV FIRST
        if action == "mark":

            with open(record_file, "r") as f:
                reader = csv.reader(f)

                for row in reader:
                    student_id, email, name, roll, section = row

                    if section == selected_section:

                        selected_status = request.POST.get(f"status_{student_id}")

                        student_csv = os.path.join(
                            settings.MEDIA_ROOT,
                            "stu_record",
                            f"{student_id}.csv"
                        )

                        if not os.path.exists(student_csv):
                            open(student_csv, "w").close()

                        lines = []
                        updated = False

                        with open(student_csv, "r") as sf:
                            lines = sf.readlines()

                        new_lines = []

                        for line in lines:
                            if today in line:
                                new_lines.append(f"{today},{selected_status}\n")
                                updated = True
                            else:
                                new_lines.append(line)

                        if not updated:
                            new_lines.append(f"{today},{selected_status}\n")

                        with open(student_csv, "w") as sf:
                            sf.writelines(new_lines)

        # 🔥 STEP 2: FETCH AGAIN AFTER UPDATE

        with open(record_file, "r") as f:
            reader = csv.reader(f)

            for row in reader:
                student_id, email, name, roll, section = row

                if section == selected_section:

                    student_csv = os.path.join(
                        settings.MEDIA_ROOT,
                        "stu_record",
                        f"{student_id}.csv"
                    )

                    status = "Absent"

                    if os.path.exists(student_csv):
                        with open(student_csv, "r") as sf:
                            for line in sf.readlines():
                                if today in line:
                                    status = line.strip().split(",")[1]

                    # 🔥 COUNTING LOGIC
                    if status == "Present":
                        present_count += 1
                    else:
                        absent_count += 1

                    students.append({
                        "id": student_id,
                        "name": name,
                        "roll": roll,
                        "status": status
                    })

    return render(request, "mark_attendence.html", {
        "sections": sections,
        "students": students,
        "selected_section": selected_section,
        "present_count": present_count,
        "absent_count": absent_count
    })




# def manual_attendance(request):

#     section_file = os.path.join(settings.MEDIA_ROOT, "section.csv")
#     record_file = os.path.join(settings.MEDIA_ROOT, "records.csv")

#     sections = []
#     students = []
#     selected_section = None
#     today = str(date.today())

#     # Load Sections
#     with open(section_file, "r") as f:
#         reader = csv.reader(f)
#         for row in reader:
#             sections.append(row[0])

#     if request.method == "POST":

#         selected_section = request.POST.get("section")
#         action = request.POST.get("action")

#         # Load students from records.csv
#         with open(record_file, "r") as f:
#             reader = csv.reader(f)

#             for row in reader:
#                 student_id, email, name, roll, section = row

#                 if section == selected_section:

#                     student_csv = os.path.join(
#                         settings.MEDIA_ROOT, "stu_record", f"{student_id}.csv"
#                     )

#                     status = "Absent"

#                     if os.path.exists(student_csv):
#                         with open(student_csv, "r") as sf:
#                             if today in sf.read():
#                                 status = "Present"

#                     students.append({
#                         "id": student_id,
#                         "name": name,
#                         "roll": roll,
#                         "status": status
#                     })

#         # If Mark Attendance Button Clicked
#         if action == "mark":

#             for student in students:

#                 sid = student["id"]
#                 selected_status = request.POST.get(f"status_{sid}")

#                 student_csv = os.path.join(
#                     settings.MEDIA_ROOT, "stu_record", f"{sid}.csv"
#                 )

#                 if not os.path.exists(student_csv):
#                     open(student_csv, "w").close()

#                 with open(student_csv, "r") as f:
#                     content = f.read()

#                 if today not in content:

#                     with open(student_csv, "a") as f:
#                         f.write(f"{today},{selected_status}\n")

#                 elif selected_status == "Present" and "Present" not in content:

#                     with open(student_csv, "a") as f:
#                         f.write(f"{today},Present\n")

#     return render(request, "mark_attendence.html", {
#         "sections": sections,
#         "students": students,
#         "selected_section": selected_section
#     })

# def manual_attendance(request):

#     import csv
#     import os
#     from datetime import date
#     from django.conf import settings

#     section_file = os.path.join(settings.MEDIA_ROOT, "section.csv")
#     record_file = os.path.join(settings.MEDIA_ROOT, "records.csv")

#     sections = []
#     students = []
#     selected_section = None
#     today = str(date.today())

#     # Load Sections
#     with open(section_file, "r") as f:
#         reader = csv.reader(f)
#         for row in reader:
#             sections.append(row[0])

#     if request.method == "POST":

#         selected_section = request.POST.get("section")
#         action = request.POST.get("action")

#         # Load students from records.csv
#         with open(record_file, "r") as f:
#             reader = csv.reader(f)

#             for row in reader:
#                 student_id, email, name, roll, section = row

#                 if section == selected_section:

#                     student_csv = os.path.join(
#                         settings.MEDIA_ROOT, "stu_record", f"{student_id}.csv"
#                     )

#                     status = "Absent"

#                     if os.path.exists(student_csv):
#                         with open(student_csv, "r") as sf:
#                             lines = sf.readlines()
#                             for line in lines:
#                                 if today in line:
#                                     status = line.strip().split(",")[1]

#                     students.append({
#                         "id": student_id,
#                         "name": name,
#                         "roll": roll,
#                         "status": status
#                     })

#         # 🔥 MARK ATTENDANCE (UPDATE LOGIC)
#         if action == "mark":

#             for student in students:

#                 sid = student["id"]
#                 selected_status = request.POST.get(f"status_{sid}")

#                 student_csv = os.path.join(
#                     settings.MEDIA_ROOT, "stu_record", f"{sid}.csv"
#                 )

#                 if not os.path.exists(student_csv):
#                     open(student_csv, "w").close()

#                 updated = False
#                 lines = []

#                 # Read existing lines
#                 with open(student_csv, "r") as f:
#                     lines = f.readlines()

#                 # Modify today's record if exists
#                 new_lines = []
#                 for line in lines:
#                     if today in line:
#                         new_lines.append(f"{today},{selected_status}\n")
#                         updated = True
#                     else:
#                         new_lines.append(line)

#                 # If today not found → append
#                 if not updated:
#                     new_lines.append(f"{today},{selected_status}\n")

#                 # Write back full file (overwrite)
#                 with open(student_csv, "w") as f:
#                     f.writelines(new_lines)

#     return render(request, "mark_attendence.html", {
#         "sections": sections,
#         "students": students,
#         "selected_section": selected_section
#     })

# def manual_attendance(request):

#     import csv
#     import os
#     from datetime import date
#     from django.conf import settings

#     section_file = os.path.join(settings.MEDIA_ROOT, "section.csv")
#     record_file = os.path.join(settings.MEDIA_ROOT, "records.csv")

#     sections = []
#     selected_section = None
#     today = str(date.today())

#     # Load Sections
#     with open(section_file, "r") as f:
#         reader = csv.reader(f)
#         for row in reader:
#             sections.append(row[0])

#     students = []

#     if request.method == "POST":

#         selected_section = request.POST.get("section")
#         action = request.POST.get("action")

#         # 🔥 STEP 1: If Mark Button Clicked → Update CSV FIRST
#         if action == "mark":

#             # Loop through records.csv to update each student
#             with open(record_file, "r") as f:
#                 reader = csv.reader(f)

#                 for row in reader:
#                     student_id, email, name, roll, section = row

#                     if section == selected_section:

#                         selected_status = request.POST.get(f"status_{student_id}")

#                         student_csv = os.path.join(
#                             settings.MEDIA_ROOT,
#                             "stu_record",
#                             f"{student_id}.csv"
#                         )

#                         if not os.path.exists(student_csv):
#                             open(student_csv, "w").close()

#                         lines = []
#                         updated = False

#                         with open(student_csv, "r") as sf:
#                             lines = sf.readlines()

#                         new_lines = []

#                         for line in lines:
#                             if today in line:
#                                 new_lines.append(f"{today},{selected_status}\n")
#                                 updated = True
#                             else:
#                                 new_lines.append(line)

#                         if not updated:
#                             new_lines.append(f"{today},{selected_status}\n")

#                         with open(student_csv, "w") as sf:
#                             sf.writelines(new_lines)

#         # 🔥 STEP 2: FETCH AGAIN AFTER UPDATE (IMPORTANT FIX)

#         with open(record_file, "r") as f:
#             reader = csv.reader(f)

#             for row in reader:
#                 student_id, email, name, roll, section = row

#                 if section == selected_section:

#                     student_csv = os.path.join(
#                         settings.MEDIA_ROOT,
#                         "stu_record",
#                         f"{student_id}.csv"
#                     )

#                     status = "Absent"

#                     if os.path.exists(student_csv):
#                         with open(student_csv, "r") as sf:
#                             for line in sf.readlines():
#                                 if today in line:
#                                     status = line.strip().split(",")[1]

#                     students.append({
#                         "id": student_id,
#                         "name": name,
#                         "roll": roll,
#                         "status": status
#                     })

#     return render(request, "mark_attendence.html", {
#         "sections": sections,
#         "students": students,
#         "selected_section": selected_section
#     })
