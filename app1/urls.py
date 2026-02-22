from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("save_image/", views.save_image),
    path("train_model/", views.train_model),
    path("mark_face/", views.mark_face, name="mark_face"),
    path("recognize_face/", views.recognize_face),
    path("manual_attendance/", views.manual_attendance, name="manual_attendance"),

]
