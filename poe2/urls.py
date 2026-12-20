from django.urls import path

from poe2.views.home import HomeController

app_name = "poe2"
urlpatterns = [
    path("", HomeController.home, name="home"),
    path("farming/", HomeController.farming, name="farming"),
    path("farming/<slug:slug>/", HomeController.farming, name="farming_detail"),
    path("craft/", HomeController.craft, name="craft"),
    path("craft/<slug:slug>/", HomeController.craft, name="craft_detail"),
    path("todo/", HomeController.todo, name="todo"),
    path("todo/<int:plan_id>/edit/", HomeController.todo, name="edit"),
    path("todo/delete-completed/", HomeController.delete_completed, name="delete_completed"),
    path("todo/<int:plan_id>/toggle/", HomeController.toggle, name="toggle"),
]
