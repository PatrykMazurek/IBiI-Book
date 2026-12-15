# Anonimizacja danych

Anonimizacja danych to proces trwałego i nieodwracalnego przekształcenia danych osobowych w taki sposób, aby nie dało się już zidentyfikować konkretnej osoby fizycznej – ani bezpośrednio, ani pośrednio.

Skutecznie zanonimizowane dane przestają być danymi osobowymi w rozumieniu prawa (RODO). Oznacza to, że można je bezpiecznie udostępniać do badań naukowych, trenowania modeli AI, statystyk czy przechowywać bez ograniczeń czasowych.

### Wyróżniamy dwa główne podejścia:
* **Pseudonimizacja** – proces odwracalny na podstawie kluczy; dane nadal podlegają przepisom RODO.
* **Anonimizacja** – proces nieodwracalny; dane nie podlegają przepisom RODO.

## Główne techniki anonimizacji

1. **Supresja (usuwanie)**: Całkowite wycięcie kolumn z identyfikatorami bezpośrednimi (np. imię, nazwisko, PESEL, e-mail) lub usunięcie całych rekordów odstających (np. jedyny dyrektor w małej gminie).
2. **Generalizacja (uogólnianie)**: Obniżenie precyzji danych – np. zamiana dokładnej daty urodzenia na przedział wiekowy (25–30 lat) albo pełnego adresu na sam kod pocztowy lub województwo.
3. **Randomizacja (dodawanie szumu / permutacja)**: Celowe wprowadzenie drobnych, kontrolowanych odchyleń (np. zmiana wieku o +/- 5 lat) lub tasowanie wartości między rekordami, aby zachować rozkład statystyczny przy zerwaniu powiązania z konkretną osobą.
4. **Agregacja**: Publikowanie danych wyłącznie jako wartości zbiorczych (sumy, średnie) dla grup na tyle dużych, by nie dało się wyodrębnić pojedynczego przypadku.
5. **Dane syntetyczne**: Generowanie całkowicie nowego, sztucznego zbioru danych, który zachowuje zależności matematyczne oryginału, ale nie zawiera rzeczywistych rekordów.

## Ważne pojęcia w anonimizacji danych

Jeżeli posiadamy zbiór danych lub tabelę, w celu ich skutecznej anonimizacji należy zastosować odpowiednie modele formalne:

1. **k-anonimowość (*k-anonymity*)**: Zbiór danych spełnia warunek k-anonimowości, jeżeli każda kombinacja quasi-identyfikatorów występuje w tabeli co najmniej `k` razy. Efekt ten można osiągnąć poprzez **generalizację** (zamianę dokładnych wartości na przedziały) oraz **supresję** (usuwanie rekordów odstających).
2. **l-różnorodność (*l-diversity*)**: Wymaga, aby w każdej grupie identycznych quasi-identyfikatorów występowało co najmniej `l` różnych wartości atrybutu wrażliwego.
3. **t-bliskość (*t-closeness*)**: Wymaga, aby rozkład wartości atrybutu wrażliwego w każdej małej grupie był zbliżony do rozkładu w całej tabeli – różnica między nimi nie może przekraczać progu `t`.

## Pułapki anonimizacji

1. **Samo usunięcie nazwiska nie wystarcza**: Połączenie tzw. quasi-identyfikatorów (np. kod pocztowy + data urodzenia + płeć lub rzadkie stanowisko) pozwala zidentyfikować konkretną osobę.
2. **„Zaczernianie” PDF-ów**: Nałożenie czarnego prostokąta na tekst w edytorze PDF często nie usuwa warstwy tekstowej pod spodem – wystarczy skopiować fragment i wkleić go do Notatnika, by odczytać ukryte dane.
3. **Metadane plików**: Zapominanie o ukrytych właściwościach dokumentów (autor, historia zmian, ścieżki plików), które zdradzają tożsamość.

## Przykładowe programy

Przykładowe narzędzia do anonimizacji danych:

| Narzędzie                      | Typ danych                        | Licencja                                  | Informacje                                                                                                                                                |
|--------------------------------|-----------------------------------|-------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|
| ARX Data Anonymization Tool    | Tabele (CSV, Excel, SQL)          | Open-source (darmowe)                     | Posiada interfejs graficzny (GUI), obsługuje k-anonimowość, l-różnorodność i pozwala na żywo obserwować ryzyko reidentyfikacji vs. utratę jakości danych. |
| Amnesia                        | Zbiory relacyjne / tabele         | Open-source (darmowe)                     | Prostsza alternatywa dla ARX z przyjaznym interfejsem graficznym i wizualizacjami dla osób nietechnicznych.                                               |
| Microsoft Presidio             | Tekst nieustrukturyzowany, obrazy | Open-source (MIT, Python)                 | Wykorzystuje NLP do automatycznego wykrywania danych osobowych w tekście (np. nazwisk, numerów kart) i ich maskowania.                                    |
| sdcMicro                       | Mikrodane statystyczne            | Open-source (pakiet R)                    | Posiada interaktywny interfejs webowy (Shiny GUI), więc nie wymaga pisania całego kodu ręcznie.                                                           |
| PostgreSQL Anonymizer          | Bazy danych SQL                   | Open-source                               | Rozszerzenie do PostgreSQL, które świetnie pokazuje, jak maskować dane w bazach testowych dla programistów.                                               |
| PDF24 / Anonimizator (Windows) | Dokumenty PDF, skany              | Darmowe (PDF24) / Demo (Anonimizator)     | Pokazują, jak poprawnie i trwale usuwać dane z dokumentów PDF w trybie offline (bez wysyłania plików do chmury).                                          |

### Microsoft Presidio

Instalacja środowiska (w terminalu; w Jupyter Notebook / Google Colab należy dodać wykrzyknik `!` przed komendami):

```bash
pip install presidio-analyzer presidio-anonymizer
```

Po zainstalowaniu bibliotek należy pobrać modele językowe odpowiednie dla języka analizowanych danych.

Język angielski:
```bash
python -m spacy download en_core_web_lg
```

Język polski:
```bash
python -m spacy download pl_core_news_lg
```

Poniższy przykład przedstawia sposób uruchomienia anonimizacji:

```python
from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine

# 1. Konfiguracja polskiego modelu spaCy i mapowanie etykiet
configuration = {
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "pl", "model_name": "pl_core_news_lg"}],
    "ner_model_configuration": {
        "model_to_presidio_entity_mapping": {
            "persName": "PERSON",
            "placeName": "LOCATION",
            "geogName": "LOCATION",
            "orgName": "ORGANIZATION",
            "date": "DATE_TIME",
        }
    },
}

provider = NlpEngineProvider(nlp_configuration=configuration)
nlp_engine = provider.create_engine()

# 2. Własny rozpoznawacz (Recognizer) dla numeru PESEL
# Uwaga: prosty regex dopasuje każdy 11-cyfrowy ciąg. W wersji produkcyjnej
# należy dodać walidację sumy kontrolnej (np. nadpisując metodę validate_result).
pesel_pattern = Pattern(name="pesel_pattern", regex=r"\b\d{11}\b", score=0.6)
pesel_recognizer = PatternRecognizer(
    supported_entity="PESEL",
    patterns=[pesel_pattern],
    context=["pesel", "PESEL", "numer"],  # słowa kontekstowe podnoszą pewność wykrycia
    supported_language="pl",
)

# 3. Inicjalizacja analizatora i dodanie reguły PESEL
analyzer = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["pl"])
analyzer.registry.add_recognizer(pesel_recognizer)

# 4. Test na polskim tekście
text = "Pacjent Jan Kowalski (PESEL: 90010112345) mieszka w Warszawie i pracuje w firmie Orlen."

results = analyzer.analyze(text=text, language="pl")
anonymizer = AnonymizerEngine()
anonymized = anonymizer.anonymize(text=text, analyzer_results=results)

print("Oryginał:", text)
print("Po anonimizacji:", anonymized.text)
```

Powyższy skrypt modyfikuje dane, zamieniając np. `Jan Kowalski` na `<PERSON>`, czyli wskazując typ ukrytej informacji. Microsoft Presidio pozwala jednak na modyfikowanie danych na wiele sposobów:

| Operator | Działanie | Przykład (`Jan Kowalski` / `90010112345`) |
|----------|-----------|-------------------------------------------|
| `replace` | Podmienia tekst na dowolny własny ciąg znaków. | `[USUNIĘTO]` lub `Klient` |
| `redact` | Całkowicie wycina wykryty fragment z tekstu. | *(pusty ciąg)* |
| `mask` | Zasłania wybraną liczbę znaków (od początku lub od końca) określonym symbolem. | `*******2345` |
| `hash` | Zamienia tekst na skrót kryptograficzny (`sha256`, `sha512`, `md5`). **Uwaga:** samo haszowanie danych o niskiej entropii (np. PESEL) bez soli jest podatne na ataki brute-force i z perspektywy RODO stanowi pseudonimizację, a nie pełną anonimizację. | `a4b8c9...` (zawsze ten sam dla tej samej wartości) |
| `encrypt` | Szyfruje dane algorytmem AES za pomocą klucza (proces odwracalny – pseudonimizacja). | `gAAAAABk...` |
| `custom` | Uruchamia własną funkcję w Pythonie (np. generator Faker). | `Anna Nowak` |

Zastosowanie wybranych modyfikacji można skonfigurować w następujący sposób:

```python
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

operators = {
    # 1. Podmiana na własny tekst
    "PERSON": OperatorConfig("replace", {"new_value": "[DANE OSOBOWE]"}),
    
    # 2. Częściowe maskowanie (zasłoń 7 pierwszych znaków gwiazdką, zostaw końcówkę)
    "PESEL": OperatorConfig("mask", {
        "type": "mask",
        "masking_char": "*",
        "chars_to_mask": 7,
        "from_end": False
    }),
    
    # 3. Całkowite usunięcie nazwy miasta
    "LOCATION": OperatorConfig("redact"),
    
    # 4. Haszowanie nazwy firmy (SHA-256)
    "ORGANIZATION": OperatorConfig("hash", {"hash_type": "sha256"}),
    
    # 5. Domyślne zachowanie dla wszystkich pozostałych wykrytych encji
    "DEFAULT": OperatorConfig("replace", {"new_value": "<UKRYTO>"}),
}

anonymizer = AnonymizerEngine()
anonymized = anonymizer.anonymize(
    text=text,
    analyzer_results=results,
    operators=operators
)

print(anonymized.text)
```

## Literatura

{% embed url="https://presidio.dataprivacystack.org/" %}
{% embed url="https://dev.to/bspann/what-is-microsoft-presidio-and-why-you-need-it-setup-first-detection-6mh" %}