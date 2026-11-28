from django.urls import path

from pour_combien.views.home import HomeController

app_name = "pour_combien"

urlpatterns = [
    path("", HomeController.home, name="home"),
    path("creer/", HomeController.create, name="create"),
    path("historique/", HomeController.history, name="history"),
    path("<int:question_id>/repondre/", HomeController.answer, name="answer"),
    path("historique/<int:question_id>/", HomeController.results, name="results"),
]
