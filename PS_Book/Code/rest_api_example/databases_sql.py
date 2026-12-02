import sqlalchemy as db

engine = db.create_engine("sqlite:///books_sql.db", echo=True)

def create_table():
    query = db.text(""
                    "CREATE TABLE IF NOT EXISTS books ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT,"
                    "title VARCHAR(200) NOT NULL,"
                    "author VARCHAR(100) NOT NULL,"
                    "publisher VARCHAR(100) NOT NULL,"
                    "year INTEGER NOT NULL,"
                    "pages INTEGER NOT NULL)"
                    "")

    with engine.begin() as connection:
        connection.execute(query)
    print("Utworzono bazę danych")

def add_book(title, author, publisher, year, pages):
    query = db.text("INSERT INTO books (title, author, publisher, year, pages) "
                    "VALUES "
                    "(:title, :author, :publisher, :year, :pages)")

    params = {
        "title": title, "author": author, "publisher": publisher,
        "year": year, "pages": pages
    }

    with engine.begin() as conn:
        result = conn.execute(query, params)
        student_id = result.lastrowid
        print(student_id)

    return student_id

def get_all_books():
    with engine.begin() as conn:
        result = conn.execute(db.text("SELECT * FROM books"))
        books = result.all()

    for book in books:
        print(book.id, book.title, book.author, book.publisher, book.year, book.pages)

    return books

def update_book(id, title, author, publisher, year, pages):
    query = db.text("UPDATE books "
                    "SET "
                    "title = :title, author = :author, "
                    "publisher = :publisher, year = :year, "
                    "pages = :pages "
                    "WHERE id = :id")
    params = {
        "id" : id, "title" : title, "author" : author,
        "publisher" : publisher, "year" : year, "pages" : pages
    }

    with engine.begin() as conn:
        result = conn.execute(query, params)
        update_row = result.rowcount
    print(f"Zaktualizowano rekordów: {update_row}")

def delete_book(book_id):
    query = db.text("DELETE FROM books "
                    "WHERE id = :id")

    with engine.begin() as conn:
        result = conn.execute(query, {'id': book_id })
        delete_cunt = result.rowcount
        print(f"usunięte rekordy {delete_cunt}" )

def main():
    create_table()
    # add_book("test", "nieznany", "nowy świat", 2025, 300)
    get_all_books()
    # delete_book(1)
    update_book(2, "test_u", "nieznany", "nowe wydawnictwo", 2024, 200)
    get_all_books()

if __name__=="__main__":
    main()