"""Fictional profiles and a repeatable, varied weekly demonstration schedule."""

TRAINERS = [
    dict(slug='anna-nowak', name='Anna Nowak', specialty='Mobilność i spokojny start', experience_years=6,
         bio='Pomaga odzyskać swobodę ruchu i oswoić pierwsze treningi. Łączy ćwiczenia mobilności, pracę z oddechem i spokojne budowanie siły. Na konsultacji wspólnie ustalicie cel oraz komfortowe tempo pracy.',
         qualifications=['Instruktorka rekreacji ruchowej', 'Szkolenie z mobilności i stretchingu', 'Kurs pierwszej pomocy'],
         photo_id=16966329, photo_source='https://www.pexels.com/photo/female-trainer-instructing-a-male-athlete-16966329/', club=0),
    dict(slug='michal-wojcik', name='Michał Wójcik', specialty='Siła i technika ćwiczeń', experience_years=8,
         bio='Uczy pewnego poruszania się po siłowni: od pierwszego przysiadu po świadome zwiększanie obciążeń. Stawia na technikę, regularność i plan dopasowany do codziennego życia, bez presji na rekordy.',
         qualifications=['Trener personalny', 'Instruktor treningu siłowego', 'Szkolenie z programowania treningu'],
         photo_id=17883763, photo_source='https://www.pexels.com/photo/man-with-a-trainer-at-the-gym-17883763/', club=1),
    dict(slug='julia-kowalska', name='Julia Kowalska', specialty='Kondycja i trening funkcjonalny', experience_years=5,
         bio='Zamienia trening w konkretną dawkę energii. Łączy ćwiczenia funkcjonalne z pracą nad wytrzymałością, a poziom trudności dobiera do Twojego doświadczenia. Pomoże zbudować nawyk ruchu i przygotować pierwszy plan.',
         qualifications=['Trenerka personalna', 'Instruktorka fitness', 'Szkolenie z treningu funkcjonalnego'],
         photo_id=7697769, photo_source='https://www.pexels.com/photo/a-personal-trainer-handing-a-dumbbell-to-her-client-7697769/', club=0),
    dict(slug='tomasz-zielinski', name='Tomasz Zieliński', specialty='Sprawność i trening dla początkujących', experience_years=7,
         bio='Pomaga wrócić do regularnego ruchu po dłuższej przerwie. Buduje plany oparte na prostych ćwiczeniach, stopniowym postępie i realnych celach. Na konsultacji pokaże, od czego zacząć i jak korzystać ze sprzętu.',
         qualifications=['Trener personalny', 'Instruktor treningu funkcjonalnego', 'Kurs treningu z kettlebell'],
         photo_id=35986386, photo_source='https://www.pexels.com/photo/personal-trainer-assisting-with-incline-dumbbell-press-35986386/', club=1),
]

# Monday through Sunday: name, category, trainer index, hour, minute, duration, club.
WEEK = [
    [('Poranna mobilność', 'Mobilność', 0, 7, 30, 45, 0), ('Siła od podstaw', 'Siła', 1, 17, 0, 60, 1), ('Interwałowy start', 'Cardio', 2, 18, 30, 45, 0), ('Zdrowe plecy', 'Mobilność', 3, 20, 0, 45, 1)],
    [('Joga na dobry dzień', 'Joga', 0, 8, 0, 60, 0), ('Kettlebell Flow', 'Siła', 3, 16, 30, 50, 1), ('Cardio Dance', 'Cardio', 2, 18, 0, 45, 0), ('Stretch & Relax', 'Mobilność', 0, 19, 30, 45, 1)],
    [('Core & Balance', 'Stabilizacja', 3, 7, 0, 45, 1), ('Technika ze sztangą', 'Siła', 1, 17, 30, 60, 0), ('Obwód pełnej energii', 'Funkcjonalny', 2, 18, 45, 50, 1), ('Wieczorna joga', 'Joga', 0, 20, 0, 60, 0)],
    [('Pilates na start', 'Pilates', 0, 8, 0, 50, 1), ('Siła całego ciała', 'Siła', 1, 16, 30, 60, 0), ('Step & Sweat', 'Cardio', 2, 18, 0, 45, 1), ('Mobilne biodra', 'Mobilność', 3, 19, 30, 45, 0)],
    [('Aktywny poranek', 'Funkcjonalny', 3, 7, 30, 45, 0), ('Mocny finisz', 'Siła', 1, 17, 0, 50, 1), ('HIIT piątkowy', 'Cardio', 2, 18, 15, 40, 0), ('Oddech i rozciąganie', 'Mobilność', 0, 19, 30, 45, 1)],
    [('Weekendowy rozruch', 'Funkcjonalny', 3, 9, 0, 50, 1), ('Joga w swoim tempie', 'Joga', 0, 10, 15, 60, 0), ('Siłowy duet', 'Siła', 1, 12, 0, 60, 1), ('Cardio Mix', 'Cardio', 2, 15, 0, 45, 0)],
    [('Niedzielny stretch', 'Mobilność', 0, 9, 30, 45, 0), ('Sprawność bez pośpiechu', 'Funkcjonalny', 3, 11, 0, 50, 1), ('Stabilny core', 'Stabilizacja', 1, 13, 0, 45, 0), ('Reset przed tygodniem', 'Joga', 0, 17, 0, 60, 1)],
]

