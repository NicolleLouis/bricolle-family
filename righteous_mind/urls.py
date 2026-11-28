from django.urls import path

from righteous_mind.views.home import HomeController

app_name = "righteous_mind"

urlpatterns = [
    path("", HomeController.home, name="home"),
    path("sondage/", HomeController.survey, name="survey"),
    path("sondage/recommencer/", HomeController.restart_survey, name="restart_survey"),
    path("resultat/", HomeController.result, name="result"),
    path("livre/", HomeController.book, name="book"),
]
