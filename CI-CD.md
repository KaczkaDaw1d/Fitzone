# Automatyczne testy i wdrożenia FitZone

CI/CD automatyzuje sprawdzanie kodu i publikowanie aplikacji. Zapisanie pliku na komputerze nie zmienia strony online: trzeba wysłać zmiany do GitHub.

## Jak opublikować zmianę

1. Zmień kod w edytorze i zapisz pliki.
2. Sprawdź zmiany poleceniem `git diff`, dodaj wybrane pliki przez `git add`, a następnie utwórz commit: `git commit -m "Opis zmiany"`.
3. Wyślij commit: `git push origin main`.
4. GitHub Actions automatycznie sprawdzi backend i zbuduje frontend. Wynik znajdziesz w zakładce **Actions → FitZone checks** w repozytorium.
5. Niezależnie Vercel automatycznie pobierze commit z gałęzi produkcyjnej `main`, zbuduje aplikację i po udanym wdrożeniu opublikuje ją pod dotychczasowym adresem. Postęp znajdziesz w **Vercel → fitzone → Deployments**.

Adres aplikacji: https://fitzone-rho-fawn.vercel.app/

## Co wykonuje CI

Plik `.github/workflows/checks.yml` uruchamia GitHub Actions po pushu i po otwarciu lub aktualizacji pull requesta. Można też uruchomić go ręcznie przyciskiem **Run workflow**.

- Backend: Python 3.12, tymczasowa baza PostgreSQL 17, instalacja zależności, sprawdzenie konfiguracji Django, kontrola brakujących migracji i testy aplikacji.
- Frontend: Node.js 22, instalacja zależności z pliku blokady pnpm i kompilacja React.
- Workflow ma uprawnienia tylko do odczytu kodu, limity czasu i anuluje starszy przebieg tej samej gałęzi po kolejnym pushu.

Testy używają osobnej, tymczasowej bazy. Nie potrzebują haseł do Neon ani kluczy Stripe z działającej aplikacji.

## Co wykonuje CD

Integracja GitHub z istniejącym projektem Vercel odpowiada za automatyczne wdrożenia. `vercel.json` jawnie włącza wdrożenia z Git i wskazuje Django oraz skrypt `scripts/build_vercel.py`.

Skrypt buduje React. W środowisku Production stosuje też migracje Django w Neon, opcjonalnie uzupełnia dane demonstracyjne i uruchamia polecenie konfiguracji administratora. Django i Vercel przygotowują pliki statyczne do udostępnienia przeglądarce. Sekrety pozostają w zmiennych środowiskowych Vercel.

W tej konfiguracji CI i budowanie na Vercel uruchamiają się równolegle. Czerwony wynik testów GitHub Actions sam nie blokuje publikacji przez Vercel. Błąd kompilacji lub migracji przerywa wdrożenie. Przed scaleniem zmian do `main` należy sprawdzić zielone wyniki CI dla pull requesta.

Samo wdrożenie nie wymaga ponownego importowania repozytorium, kopiowania plików do Vercel ani pozostawiania włączonego własnego komputera. Dla zmian bazy nadal trzeba przygotować i wysłać odpowiednie pliki migracji.

## Materiały

- GitHub Actions: https://docs.github.com/en/actions/about-github-actions/understanding-github-actions
- Wdrożenia z Git: https://vercel.com/docs/git
- Konfiguracja integracji: https://vercel.com/docs/project-configuration/git-configuration

