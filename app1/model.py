import os
import cv2
import numpy as np
from django.conf import settings


def train_face_model():

    dataset_path = os.path.join(settings.MEDIA_ROOT, "datasets")

    faces = []
    labels = []

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_detector = cv2.CascadeClassifier(cascade_path)

    for student_id in os.listdir(dataset_path):

        student_folder = os.path.join(dataset_path, student_id)

        if not os.path.isdir(student_folder):
            continue

        for image_name in os.listdir(student_folder):

            image_path = os.path.join(student_folder, image_name)

            img = cv2.imread(image_path)

            if img is None:
                continue

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            detected_faces = face_detector.detectMultiScale(gray, 1.1, 4)

            for (x, y, w, h) in detected_faces:
                face = gray[y:y+h, x:x+w]
                faces.append(face)
                labels.append(int(student_id))

    if len(faces) == 0:
        return False

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(faces, np.array(labels))

    model_path = os.path.join(settings.MEDIA_ROOT, "face_trained_model.yml")
    recognizer.save(model_path)

    return True
