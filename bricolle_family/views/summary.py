from django.shortcuts import render

class SummaryView:
    @staticmethod
    def home(request):
        modules = [
            {"name": "À voir & à lire", "url": "/watchlist/", "color": "#7257c5"},
            {"name": "Pour combien ?", "url": "/pour_combien/", "color": "#674573"},
            {"name": "Agathe", "url": "/agathe/", "color": "#e09cff"},
            {"name": "Flash Cards", "url": "/flash_cards/", "color": "#16a085"},
            {"name": "Corwave", "url": "/corwave/", "color": "#0f766e"},
            {"name": "Games", "url": "/games", "color": "#ffbe5c"},
            {"name": "More...", "url": "/more", "color": "#3498db"},
        ]
        return render(request, "bricolle_family/summary.html", {"modules": modules})

    @staticmethod
    def games(request):
        modules = [
            {"name": "Altered", "url": "/altered/", "color": "#2C3E50"},
            {"name": "Runeterra", "url": "/runeterra/", "color": "#4A7F4C"},
            {"name": "Games Collection", "url": "/games_collection/", "color": "#8e44ad"},
            {"name": "Seven and Half", "url": "/seven_and_half/", "color": "#1f6f8b"},
            {"name": "Slay The Spire 2", "url": "/slay_the_spire2/", "color": "#8b5cf6"},
            {"name": "Albion Online", "url": "/albion_online/", "color": "#8c6d3f"},
        ]
        return render(request, "bricolle_family/summary.html", {"modules": modules})

    @staticmethod
    def more(request):
        modules = [
            {"name": "Admin", "url": "/admin/", "color": "#3498db"},
            {"name": "Baby Name", "url": "/baby_name/", "color": "#ff6b6b"},
            {"name": "Finance Simulator", "url": "/finance_simulator/", "color": "#1abc9c"},
            {"name": "Documents", "url": "/documents/", "color": "#4A7F4C"},
            {"name": "Capitalism", "url": "/capitalism/", "color": "#2ecc71"},
            {"name": "The Righteous Mind", "url": "/righteous_mind/", "color": "#674573"},
        ]
        return render(request, "bricolle_family/summary.html", {"modules": modules})
