from django.urls import path

from watchlist.views.home import HomeController

app_name = "watchlist"

urlpatterns = [
    path("", HomeController.home, name="home"),
    path("add/", HomeController.add, name="add"),
    path("<int:entry_id>/delete/", HomeController.delete, name="delete"),
    path("<int:entry_id>/move/", HomeController.move, name="move"),
]
