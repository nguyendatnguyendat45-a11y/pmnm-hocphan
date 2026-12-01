"""Thêm sách mẫu vào CSDL. Chạy: python them_sach.py  (đặt cùng thư mục với app.py).
Sách đã có (trùng tên) sẽ được bỏ qua, nên chạy nhiều lần cũng không bị trùng."""
from app import app, db, Book, Category

# (tên sách, tác giả, danh mục, giá, tồn kho, năm)
DATA = [
    ('Fluent Python', 'Luciano Ramalho', 'Lập trình', 210000, 18, 2022),
    ('Python Crash Course', 'Eric Matthes', 'Lập trình', 165000, 25, 2023),
    ('Automate the Boring Stuff with Python', 'Al Sweigart', 'Lập trình', 140000, 22, 2019),
    ('Learning SQL', 'Alan Beaulieu', 'Cơ sở dữ liệu', 175000, 14, 2020),
    ('SQL Antipatterns', 'Bill Karwin', 'Cơ sở dữ liệu', 130000, 8, 2010),
    ('Designing Data-Intensive Applications', 'Martin Kleppmann', 'Cơ sở dữ liệu', 290000, 6, 2017),
    ('Computer Networking: A Top-Down Approach', 'James Kurose, Keith Ross', 'Mạng', 260000, 10, 2021),
    ('The Pragmatic Programmer', 'David Thomas, Andrew Hunt', 'Kỹ năng lập trình', 195000, 4, 2019),
    ('Refactoring', 'Martin Fowler', 'Kỹ năng lập trình', 210000, 9, 2018),
    ("Don't Make Me Think", 'Steve Krug', 'Thiết kế', 150000, 12, 2014),
    ('The Design of Everyday Things', 'Don Norman', 'Thiết kế', 170000, 0, 2013),
    ('The Linux Command Line', 'William Shotts', 'Công cụ', 160000, 16, 2019),
    ('Docker Deep Dive', 'Nigel Poulton', 'Công cụ', 185000, 7, 2023),
]

with app.app_context():
    added = 0
    for title, author, cname, price, stock, year in DATA:
        if Book.query.filter(db.func.lower(Book.title) == title.lower()).first():
            continue
        cat = Category.query.filter_by(name=cname).first() or Category(name=cname)
        db.session.add(Book(title=title, author=author, category=cat, price=price, stock=stock, year=year,
                            description=f'Giới thiệu ngắn về "{title}".'))
        added += 1
    db.session.commit()
    print(f'Đã thêm {added} sách. Tổng số đầu sách: {Book.query.count()}')