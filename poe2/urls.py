from django.urls import path

from poe2.views.home import HomeController

app_name = "poe2"
urlpatterns = [
    path("", HomeController.home, name="home"),
    path("farming/", HomeController.farming, name="farming"),
    path("farming/<int:guide_id>/", HomeController.farm, name="farm"),
    path("craft/", HomeController.craft, name="craft"),
    path("todo/", HomeController.todo, name="todo"),
    path("todo/<int:plan_id>/toggle/", HomeController.toggle, name="toggle"),
]
