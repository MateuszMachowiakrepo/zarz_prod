"""Baza wiedzy wskazówek."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    INSERT INTO tips (trigger, category_match, title, body, priority) VALUES
    ('exceeded', 'jedzenie', 'Zaplanuj posiłki na resztę miesiąca',
     'Zrób listę zakupów na cały tydzień i gotuj na 2-3 dni naprzód. Najwięcej oszczędzisz, rezygnując z dowozów i jedzenia na mieście.', 10),
    ('exceeded', 'rozrywka', 'Przejdź na darmowe wyjścia',
     'Wybierz wydarzenia uczelniane, koła naukowe i wejściówki studenckie. Sprawdź też, z których subskrypcji nie korzystasz.', 10),
    ('exceeded', 'transport', 'Policz, czy opłaca się bilet okresowy',
     'Semestralny bilet ze zniżką studencką zwykle wychodzi taniej niż bilety jednorazowe i przejazdy na aplikację.', 10),
    ('exceeded', 'rachunki', 'Sprawdź, co podniosło rachunki',
     'Porównaj ostatnie rachunki z poprzednimi. Zmiana abonamentu na niższy to jednorazowy wysiłek i oszczędność co miesiąc.', 10),
    ('exceeded', 'czynsz', 'Dostosuj limit do realnego czynszu',
     'Czynsz to koszt stały. Jeśli jest wyższy niż limit, zwiększ jego udział w kreatorze i zmniejsz kategorię, z której łatwiej zrezygnować.', 10),
    ('exceeded', NULL, 'Wstrzymaj wydatki, które mogą poczekać',
     'Limit kategorii {kategoria} jest przekroczony o {kwota}. Przenieś na kolejny miesiąc zakupy, które nie są konieczne.', 100),
    ('at_risk', 'jedzenie', 'Trzymaj się dziennej kwoty na jedzenie',
     'Na jedzenie możesz wydawać do {dziennie} dziennie. Pomaga lista zakupów i lunch zabrany z domu.', 10),
    ('at_risk', 'rozrywka', 'Wybierz jedno wyjście zamiast kilku',
     'Zdecyduj teraz, na co najbardziej chcesz wydać resztę budżetu na rozrywkę, i odpuść pozostałe.', 10),
    ('at_risk', 'transport', 'Ogranicz przejazdy na aplikację',
     'Zamień część przejazdów na komunikację miejską, rower miejski albo spacer.', 10),
    ('at_risk', NULL, 'Zwolnij tempo wydatków',
     'W tym tempie w kategorii {kategoria} zabraknie {kwota}. Zmieścisz się, wydając do {dziennie} dziennie.', 100),
    ('general', NULL, 'Zacznij od poduszki finansowej',
     'Odkładaj małą, stałą kwotę zaraz po wpływie pieniędzy. Pierwszy cel to równowartość jednego miesiąca wydatków.', 10),
    ('general', NULL, 'Wpisuj wydatek od razu',
     'Wpisanie wydatku przy kasie zajmuje kilka sekund, a prognoza działa tym lepiej, im pełniejsze są dane.', 20),
    ('general', NULL, 'Zasada 24 godzin',
     'Przy większym zakupie poczekaj dobę. Jeśli nadal go potrzebujesz i mieści się w limicie, kup bez wyrzutów sumienia.', 30),
    ('general', NULL, 'Pytaj o zniżki studenckie',
     'Legitymacja działa nie tylko w komunikacji: także w kinach, muzeach, na siłowniach i przy subskrypcjach.', 40);
    """)


def downgrade():
    op.execute("DELETE FROM tips")
