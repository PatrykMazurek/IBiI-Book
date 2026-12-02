
from sqlalchemy import create_engine, String, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker
)


# ==================================================
# 1. KONFIGURACJA POŁĄCZENIA Z BAZĄ DANYCH
# ==================================================

engine = create_engine( "sqlite:///uczelnia_orm.db", echo=False )
SessionLocal = sessionmaker(bind=engine)

# ==================================================
# 2. DEFINICJA MODELU ORM
# ==================================================

class Base(DeclarativeBase):
    pass

class Student(Base):

    __tablename__ = "studenci"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column( primary_key=True)
    imie: Mapped[str] = mapped_column(String(50) )
    nazwisko: Mapped[str] = mapped_column( String(100) )
    wiek: Mapped[int] = mapped_column()
    kierunek: Mapped[str] = mapped_column( String(100) )

    def __repr__(self):
        return (
            f"{self.id} | "
            f"{self.imie} {self.nazwisko} | "
            f"{self.wiek} | {self.kierunek}"
        )


# ==================================================
# 3. TWORZENIE TABELI - CREATE TABLE
# ==================================================

def utworz_tabele():

    Base.metadata.create_all(engine)


# ==================================================
# 4. DODAWANIE REKORDU - INSERT (CREATE)
# ==================================================

def dodaj_studenta(imie, nazwisko, wiek, kierunek):

    with SessionLocal.begin() as session:

        student = Student(
            imie=imie,
            nazwisko=nazwisko,
            wiek=wiek,
            kierunek=kierunek
        )

        session.add(student)
        session.flush()

        student_id = student.id

    return student_id


# ==================================================
# 5. POBIERANIE WSZYSTKICH REKORDÓW - SELECT (READ)
# ==================================================

def pobierz_studentow():

    with SessionLocal() as session:

        stmt = select(Student).order_by(Student.id)

        studenci = session.scalars(stmt).all()

        for student in studenci:
            print(student)

        return studenci


# ==================================================
# 6. POBIERANIE JEDNEGO REKORDU - SELECT WHERE
# ==================================================

def pobierz_studenta(student_id):

    with SessionLocal() as session:

        student = session.get(Student, student_id)

        if student is not None:
            print(student)
        else:
            print("Nie znaleziono studenta.")

        return student


# ==================================================
# 7. FILTROWANIE I SORTOWANIE REKORDÓW
# ==================================================

def filtruj_studentow(min_wiek, kierunek):

    with SessionLocal() as session:

        stmt = (
            select(Student)
            .where(
                Student.wiek >= min_wiek,
                Student.kierunek == kierunek
            )
            .order_by(
                Student.wiek.desc(),
                Student.id
            )
        )

        studenci = session.scalars(stmt).all()

        for student in studenci:
            print(student)

        return studenci


# ==================================================
# 8. AKTUALIZACJA REKORDU - UPDATE (UPDATE)
# ==================================================

def aktualizuj_studenta(
    student_id, imie, nazwisko, wiek, kierunek
):

    with SessionLocal.begin() as session:

        student = session.get(Student, student_id)

        if student is None:
            return 0

        student.imie = imie
        student.nazwisko = nazwisko
        student.wiek = wiek
        student.kierunek = kierunek

    return 1


# ==================================================
# 9. USUWANIE REKORDU - DELETE (DELETE)
# ==================================================

def usun_studenta(student_id):

    with SessionLocal.begin() as session:

        student = session.get(Student, student_id)

        if student is None:
            return 0

        session.delete(student)

    return 1


# ==================================================
# 10. PROGRAM GŁÓWNY - TESTOWANIE OPERACJI CRUD
# ==================================================

def main():

    # Tworzenie tabeli
    utworz_tabele()

    # CREATE - dodawanie studentów
    id_jan = dodaj_studenta(
        "Jan", "Kowalski", 22, "Informatyka"
    )

    id_anna = dodaj_studenta(
        "Anna", "Nowak", 21, "Informatyka"
    )

    id_piotr = dodaj_studenta(
        "Piotr", "Mazur", 24, "Zarządzanie"
    )

    dodaj_studenta(
        "Maria", "Wójcik", 23, "Informatyka"
    )

    dodaj_studenta(
        "Adam", "Lis", 20, "Automatyka"
    )

    # READ - pobieranie wszystkich studentów
    print("\nREAD - wszyscy studenci:")
    pobierz_studentow()

    # READ - pobieranie jednego studenta
    print("\nREAD - student według ID:")
    pobierz_studenta(id_jan)

    # READ - filtrowanie studentów
    print("\nREAD - filtrowanie:")
    filtruj_studentow(22, "Informatyka")

    # UPDATE - aktualizacja studenta
    print("\nUPDATE - zmiana wieku Anny:")

    aktualizuj_studenta(
        id_anna,
        "Anna",
        "Nowak",
        22,
        "Informatyka"
    )

    pobierz_studenta(id_anna)

    # DELETE - usuwanie studenta
    print("\nDELETE - usunięcie Piotra:")
    usun_studenta(id_piotr)

    # Wyświetlenie końcowej zawartości tabeli
    print("\nKońcowa zawartość tabeli:")
    pobierz_studentow()


if __name__ == "__main__":
    main()
