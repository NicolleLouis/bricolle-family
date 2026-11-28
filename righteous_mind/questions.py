from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    title: str
    description: str


@dataclass(frozen=True)
class ScenarioPair:
    foundation: str
    first: Scenario
    second: Scenario
    score_weight: int


FATHER_SLAP_SCENARIO = Scenario(
    "Une gifle à votre père",
    "Dans un sketch comique, vous giflez votre père qui a donné son accord.",
)

# Reformulations françaises de la figure 7.1 de The Righteous Mind.
SCENARIO_PAIRS = (
    ScenarioPair(
        "Attention à autrui",
        Scenario("Une piqûre dans votre bras", "Vous vous piquez le bras avec une aiguille stérile."),
        Scenario(
            "Une piqûre à un enfant inconnu",
            "Vous utilisez une aiguille stérile pour piquer le bras d’un enfant que vous ne connaissez pas.",
        ),
        score_weight=-1,
    ),
    ScenarioPair(
        "Équité",
        Scenario(
            "Un téléviseur livré par erreur",
            "Un ami vous offre un téléviseur à écran plasma. Il l’a reçu gratuitement l’an dernier "
            "à cause d’une erreur du fabricant. Vous acceptez le cadeau.",
        ),
        Scenario(
            "Un téléviseur volé",
            "Un ami vous offre un téléviseur à écran plasma. L’an dernier, il l’a acheté à quelqu’un "
            "qui l’avait volé à une famille aisée. Vous acceptez le cadeau.",
        ),
        score_weight=-1,
    ),
    ScenarioPair(
        "Loyauté",
        Scenario(
            "Une critique à la radio de votre pays",
            "Vous appelez anonymement une émission de radio dans votre pays pour formuler "
            "une critique de votre pays que vous jugez fondée.",
        ),
        Scenario(
            "Une critique à la radio à l’étranger",
            "Vous appelez anonymement une émission de radio à l’étranger pour formuler "
            "une critique de votre pays que vous jugez fondée.",
        ),
        score_weight=1,
    ),
    ScenarioPair(
        "Autorité",
        Scenario(
            "Une gifle à un ami",
            "Dans un sketch comique, vous giflez un ami qui a donné son accord.",
        ),
        FATHER_SLAP_SCENARIO,
        score_weight=1,
    ),
    ScenarioPair(
        "Pureté et sacré",
        Scenario(
            "Une pièce burlesque",
            "Vous assistez à une pièce expérimentale de trente minutes. Sur scène, les acteurs "
            "tombent à répétition et se débattent avec des problèmes pourtant simples.",
        ),
        Scenario(
            "Une pièce avec des acteurs qui imitent des animaux",
            "Vous assistez à une pièce expérimentale de trente minutes où les acteurs imitent "
            "des animaux, rampent nus et grognent comme des chimpanzés.",
        ),
        score_weight=1,
    ),
)

QUESTIONS = tuple(pair.first for pair in SCENARIO_PAIRS) + tuple(pair.second for pair in SCENARIO_PAIRS)
ANSWER_CHOICES = (
    (0, "0 €"),
    (1, "100 €"),
    (2, "10\u202f000 €"),
    (3, "1\u202f000\u202f000 €"),
    (4, "Je ne le ferais jamais, quel que soit le montant d’argent"),
)
