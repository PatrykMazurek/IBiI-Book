from sqlalchemy import create_engine, String, Integer, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

engine = create_engine( "sqlite:///uczelnia_orm.db", echo=False)
SessionLocal = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    author: Mapped[str] = mapped_column(String(100), nullable=False)
    publisher: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False)

    def __repr__(self):
        return f"{self.id} | {self.title} | {self.author} | {self.publisher} | {self.year} | {self.pages}"

def create_table():
    Base.metadata.create_all(engine)

def add_book(title, author, publisher, year, pages):
    with SessionLocal.begin() as session:

        book = Book(title=title, author=author, publisher=publisher,
                    year=year, pages=pages)
        session.add(book)
        session.flush()
        book_id = book.id
    return book_id

def get_all_books():
    with SessionLocal.begin() as session:
        query = select(Book).order_by(Book.id)
        books = session.scalars(query).all()

        for book in books:
            print(book)
    return books

def update_book(id, title, author, publisher, year, pages):
    with SessionLocal.begin() as session:
        book = session.get(Book, id)

        if book is None:
            return 0

        book.title = title
        book.author = author
        book.publisher = publisher
        book.year = year
        book.pages = pages

        return 1

def del_book(id):
    with SessionLocal.begin() as session:
        book = session.get(Book, id)

        if book is None:
            return 0
        session.delete(book)
        return 1

def main():
    create_table()

    # b1 = add_book("testowa", "nieznany", "Nowy świat", 2024, 120)
    # b2 = add_book("testowy_2", "nieznany", "Nowy świat", 2025, 200)

    get_all_books()
    update_book(2, "powieść z nand", "Nieznany", "Świat książki", 2020, 40)
    get_all_books()


if __name__ == "__main__":
    main()

