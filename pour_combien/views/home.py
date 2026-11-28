from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from pour_combien.forms import AnswerForm, QuestionForm
from pour_combien.models import Question
from pour_combien.services.question_history import QuestionHistory
from pour_combien.services.question_queue import QuestionQueue
from pour_combien.services.result_board import ResultBoard


class HomeController:
    @staticmethod
    @require_safe
    def home(request):
        return render(request, "pour_combien/home.html", {
            "question": QuestionQueue(request.user).next_question(),
            "form": AnswerForm(),
        })

    @staticmethod
    @require_POST
    def answer(request, question_id):
        question = get_object_or_404(Question, pk=question_id)
        form = AnswerForm(request.POST)
        if form.is_valid():
            QuestionQueue(request.user).submit(question, form.cleaned_data["amount"])
            return redirect("pour_combien:results", question_id=question.pk)

        return render(request, "pour_combien/home.html", {"question": question, "form": form})

    @staticmethod
    @require_http_methods(["GET", "HEAD", "POST"])
    def create(request):
        form = QuestionForm(request.POST if request.method == "POST" else None)
        if request.method == "POST" and form.is_valid():
            form.save()
            return redirect("pour_combien:home")

        return render(request, "pour_combien/create.html", {"form": form})

    @staticmethod
    @require_safe
    def history(request):
        search = request.GET.get("q", "").strip()
        return render(request, "pour_combien/history.html", {
            "search": search,
            "questions": QuestionHistory().questions(search),
        })

    @staticmethod
    @require_safe
    def results(request, question_id):
        question = get_object_or_404(Question, pk=question_id)
        return render(request, "pour_combien/results.html", {
            "question": question,
            "board": ResultBoard.for_question(question, request.user),
        })
