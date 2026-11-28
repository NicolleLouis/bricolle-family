from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from righteous_mind.forms import GlobalResultRatingForm, SurveyAnswerForm
from righteous_mind.questions import QUESTIONS
from righteous_mind.services.result_board import ResultBoard
from righteous_mind.services.survey import Survey


class HomeController:
    @staticmethod
    @require_safe
    @never_cache
    def home(request):
        return render(request, "righteous_mind/home.html", {"survey": Survey(request.user)})

    @staticmethod
    @require_http_methods(["GET", "HEAD", "POST"])
    @never_cache
    def survey(request):
        survey = Survey(request.user)
        if survey.is_complete:
            return render(request, "righteous_mind/survey_restart.html", {"survey": survey})

        question_number = len(survey.answers) + 1
        form = SurveyAnswerForm(initial={"question_number": question_number})
        if request.method == "POST":
            if request.POST.get("question_number") != str(question_number):
                return redirect("righteous_mind:survey")

            form = SurveyAnswerForm(request.POST)
            if form.is_valid():
                survey.submit(**form.cleaned_data)
                return redirect("righteous_mind:result" if survey.is_complete else "righteous_mind:survey")

        return render(request, "righteous_mind/survey.html", {
            "survey": survey,
            "form": form,
            "question": QUESTIONS[question_number - 1],
            "question_number": question_number,
            "question_count": len(QUESTIONS),
        })

    @staticmethod
    @require_POST
    @never_cache
    def restart_survey(request):
        Survey(request.user).restart()
        return redirect("righteous_mind:survey")

    @staticmethod
    @require_http_methods(["GET", "HEAD", "POST"])
    @never_cache
    def result(request):
        survey = Survey(request.user)
        if not survey.is_complete:
            return redirect("righteous_mind:survey")

        board = ResultBoard(survey)
        if request.method == "POST":
            form = GlobalResultRatingForm(request.POST)
            if not form.is_valid():
                return HttpResponseBadRequest("Appréciation invalide.")
            board.rate(**form.cleaned_data)
            return redirect(f'{reverse("righteous_mind:result")}#appreciation')

        return render(request, "righteous_mind/result.html", {
            "survey": survey,
            "participants": board.participants(),
            "rating_options": board.rating_options(),
            "father_slap_rates": board.father_slap_rates(),
        })

    @staticmethod
    @require_safe
    @never_cache
    def book(request):
        return render(request, "righteous_mind/book.html", {"survey": Survey(request.user)})
