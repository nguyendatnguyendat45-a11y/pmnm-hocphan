import os
from datetime import datetime
from typing import Optional

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import (DeclarativeBase, Mapped, joinedload, mapped_column,
                            relationship)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-chi-dung-de-phat-trien")
# Đường dẫn tương đối -> file nằm ở instance/qlsach.db
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///qlsach.db"
db.init_app(app)

LOW_STOCK = 5   # ngưỡng cảnh báo sắp hết hàng (số cuốn <= ngưỡng này)


# ===============================================================
# MODEL
# ===============================================================
class Category(db.Model):
    """Danh mục sách."""
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    books: Mapped[list["Book"]] = relationship(back_populates="category")

    def __repr__(self):
        return f"<Category {self.id} {self.name}>"


class Book(db.Model):
    """Sách, thuộc về đúng một danh mục."""
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(100), default="")
    price: Mapped[int] = mapped_column(default=0)        # đơn vị: VNĐ
    quantity: Mapped[int] = mapped_column(default=0)     # số cuốn trong kho
    year: Mapped[Optional[int]]                          # năm xuất bản (có thể trống)
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"))
    category: Mapped["Category"] = relationship(back_populates="books")
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    def __repr__(self):
        return f"<Book {self.id} {self.title}>"


with app.app_context():
    db.create_all()


@app.template_filter("vnd")
def vnd(value):
    """120000 -> '120.000 ₫'"""
    return f"{int(value or 0):,}".replace(",", ".") + " ₫"


# ===============================================================
# HÀM KIỂM TRA DỮ LIỆU
# ===============================================================
def is_uint(text):
    return text.isascii() and text.isdigit()


def read_category_form(form, current_id=None):
    values = {"name": form.get("name", "").strip(),
              "description": form.get("description", "").strip()}
    errors = {}

    if not values["name"]:
        errors["name"] = "Vui lòng nhập tên danh mục."
    elif len(values["name"]) > 100:
        errors["name"] = "Tên danh mục tối đa 100 ký tự."
    else:
        stmt = db.select(Category).where(
            func.lower(Category.name) == values["name"].lower())
        if current_id is not None:
            stmt = stmt.where(Category.id != current_id)
        if db.session.scalar(stmt):
            errors["name"] = "Tên danh mục này đã tồn tại."
    return values, errors


def read_book_form(form):
    names = ("title", "author", "price", "quantity", "year", "category_id")
    values = {k: form.get(k, "").strip() for k in names}
    errors = {}

    if not values["title"]:
        errors["title"] = "Vui lòng nhập tên sách."
    elif len(values["title"]) > 200:
        errors["title"] = "Tên sách tối đa 200 ký tự."

    if len(values["author"]) > 100:
        errors["author"] = "Tên tác giả tối đa 100 ký tự."

    # Giá: chấp nhận 50000, 50.000 hoặc 50,000 (dấu chấm/phẩy là phân cách hàng nghìn)
    price_text = values["price"].replace(".", "").replace(",", "").replace(" ", "")
    if not is_uint(price_text) or int(price_text) > 1_000_000_000:
        errors["price"] = "Giá phải là số nguyên không âm (VNĐ)."

    if not is_uint(values["quantity"]) or int(values["quantity"]) > 1_000_000:
        errors["quantity"] = "Số lượng phải là số nguyên không âm."

    if values["year"]:
        max_year = datetime.now().year + 1
        if not is_uint(values["year"]) or not 1000 <= int(values["year"]) <= max_year:
            errors["year"] = f"Năm xuất bản phải từ 1000 đến {max_year}."

    if not is_uint(values["category_id"]) or \
            db.session.get(Category, int(values["category_id"])) is None:
        errors["category_id"] = "Vui lòng chọn danh mục."

    return values, errors


def fill_book(book, values):
    """Ghi dữ liệu đã kiểm tra hợp lệ vào đối tượng Book."""
    book.title = values["title"]
    book.author = values["author"]
    price_text = values["price"].replace(".", "").replace(",", "").replace(" ", "")
    book.price = int(price_text)
    book.quantity = int(values["quantity"])
    book.year = int(values["year"]) if values["year"] else None
    book.category_id = int(values["category_id"])


# ===============================================================
# 3. DASHBOARD
# ===============================================================
@app.get("/")
def dashboard():
    stats = {
        "categories": db.session.scalar(db.select(func.count(Category.id))),
        "books": db.session.scalar(db.select(func.count(Book.id))),
        "quantity": db.session.scalar(
            db.select(func.coalesce(func.sum(Book.quantity), 0))),
        "value": db.session.scalar(
            db.select(func.coalesce(func.sum(Book.price * Book.quantity), 0))),
        "out_of_stock": db.session.scalar(
            db.select(func.count(Book.id)).where(Book.quantity == 0)),
    }

    # (danh mục, số đầu sách, tổng số cuốn) cho từng danh mục
    per_category = db.session.execute(
        db.select(Category, func.count(Book.id),
                  func.coalesce(func.sum(Book.quantity), 0))
        .outerjoin(Book, Book.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name)).all()
    max_count = max((row[1] for row in per_category), default=0) or 1

    # 5 sách thêm gần nhất (nạp sẵn danh mục để tránh truy vấn lặp)
    recent = db.session.execute(
        db.select(Book).options(joinedload(Book.category))
        .order_by(Book.created_at.desc(), Book.id.desc())
        .limit(5)).scalars().all()

    # 5 sách sắp hết hàng (ít nhất lên đầu)
    low_stock = db.session.execute(
        db.select(Book).options(joinedload(Book.category))
        .where(Book.quantity <= LOW_STOCK)
        .order_by(Book.quantity, Book.title)
        .limit(5)).scalars().all()

    return render_template("dashboard.html", stats=stats,
                           per_category=per_category, max_count=max_count,
                           recent=recent, low_stock=low_stock,
                           low_limit=LOW_STOCK)


SAMPLE_DATA = {
    "Công nghệ thông tin": ("Lập trình, cơ sở dữ liệu, mạng máy tính.", [
        ("Lập trình Python cơ bản", "Nguyễn Văn A", 120000, 15, 2022),
        ("Cơ sở dữ liệu quan hệ", "Trần Thị B", 98000, 8, 2021),
        ("Phát triển web với Flask", "Lê Văn C", 135000, 12, 2023),
    ]),
    "Kinh tế": ("Kinh tế học, quản trị, tài chính.", [
        ("Nguyên lý kinh tế vi mô", "Phạm Văn D", 85000, 20, 2020),
        ("Quản trị doanh nghiệp nhỏ", "Hoàng Thị E", 110000, 6, 2022),
    ]),
    "Văn học": ("Tiểu thuyết, truyện ngắn, thơ.", [
        ("Tuyển tập truyện ngắn hay", "Nhiều tác giả", 70000, 25, 2019),
        ("Những ngày thơ ấu", "Đỗ Văn G", 65000, 14, 2018),
    ]),
    "Thiếu nhi": ("Truyện tranh, sách giáo dục sớm.", [
        ("Truyện cổ tích chọn lọc", "Nhiều tác giả", 55000, 30, 2021),
    ]),
}


@app.post("/du-lieu-mau")
def seed():
    if db.session.scalar(db.select(func.count(Category.id))) > 0:
        flash("Đã có dữ liệu, không thêm dữ liệu mẫu nữa.", "warning")
        return redirect(url_for("dashboard"))

    for name, (description, books) in SAMPLE_DATA.items():
        category = Category(name=name, description=description)
        db.session.add(category)
        for title, author, price, quantity, year in books:
            category.books.append(Book(title=title, author=author, price=price,
                                       quantity=quantity, year=year))
    db.session.commit()
    flash("Đã thêm dữ liệu mẫu.", "success")
    return redirect(url_for("dashboard"))


# ===============================================================
# 1. CRUD DANH MỤC SÁCH
# ===============================================================
@app.get("/danh-muc")
def category_list():
    rows = db.session.execute(
        db.select(Category, func.count(Book.id))
        .outerjoin(Book, Book.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name)).all()
    return render_template("category_list.html", rows=rows)


@app.route("/danh-muc/them", methods=["GET", "POST"])
def category_create():
    values, errors = {"name": "", "description": ""}, {}
    if request.method == "POST":
        values, errors = read_category_form(request.form)
        if not errors:
            db.session.add(Category(**values))
            db.session.commit()
            flash(f"Đã thêm danh mục “{values['name']}”.", "success")
            return redirect(url_for("category_list"))
    return render_template("category_form.html", category=None,
                           values=values, errors=errors)


@app.route("/danh-muc/<int:category_id>/sua", methods=["GET", "POST"])
def category_edit(category_id):
    category = db.get_or_404(Category, category_id)
    values = {"name": category.name, "description": category.description}
    errors = {}
    if request.method == "POST":
        values, errors = read_category_form(request.form, current_id=category.id)
        if not errors:
            category.name = values["name"]
            category.description = values["description"]
            db.session.commit()
            flash(f"Đã cập nhật danh mục “{category.name}”.", "success")
            return redirect(url_for("category_list"))
    return render_template("category_form.html", category=category,
                           values=values, errors=errors)


@app.post("/danh-muc/<int:category_id>/xoa")
def category_delete(category_id):
    category = db.get_or_404(Category, category_id)
    count = db.session.scalar(
        db.select(func.count(Book.id)).where(Book.category_id == category.id))
    if count > 0:
        flash(f"Không thể xoá “{category.name}” vì còn {count} sách. "
              f"Hãy xoá hoặc chuyển các sách sang danh mục khác trước.", "danger")
    else:
        db.session.delete(category)
        db.session.commit()
        flash(f"Đã xoá danh mục “{category.name}”.", "success")
    return redirect(url_for("category_list"))


# ===============================================================
# 2. CRUD SÁCH THEO DANH MỤC
# ===============================================================
@app.get("/sach")
@app.get("/danh-muc/<int:category_id>/sach")
def book_list(category_id=None):
    category = db.get_or_404(Category, category_id) if category_id else None
    keyword = request.args.get("q", "").strip()

    stmt = (db.select(Book).options(joinedload(Book.category))
            .order_by(Book.title))
    if category:
        stmt = stmt.where(Book.category_id == category.id)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(Book.title.ilike(like) | Book.author.ilike(like))
    books = db.session.execute(stmt).scalars().all()

    categories = db.session.execute(
        db.select(Category).order_by(Category.name)).scalars().all()
    return render_template("book_list.html", books=books, category=category,
                           categories=categories, keyword=keyword)


@app.route("/sach/them", methods=["GET", "POST"])
@app.route("/danh-muc/<int:category_id>/sach/them", methods=["GET", "POST"])
def book_create(category_id=None):
    categories = db.session.execute(
        db.select(Category).order_by(Category.name)).scalars().all()
    if not categories:
        flash("Hãy tạo ít nhất một danh mục trước khi thêm sách.", "warning")
        return redirect(url_for("category_create"))

    values = {"title": "", "author": "", "price": "", "quantity": "",
              "year": "", "category_id": str(category_id or "")}
    errors = {}
    if request.method == "POST":
        values, errors = read_book_form(request.form)
        if not errors:
            book = Book()
            fill_book(book, values)
            db.session.add(book)
            db.session.commit()
            flash(f"Đã thêm sách “{book.title}”.", "success")
            return redirect(url_for("book_list", category_id=book.category_id))
    return render_template("book_form.html", book=None, categories=categories,
                           values=values, errors=errors)


@app.route("/sach/<int:book_id>/sua", methods=["GET", "POST"])
def book_edit(book_id):
    book = db.get_or_404(Book, book_id)
    categories = db.session.execute(
        db.select(Category).order_by(Category.name)).scalars().all()
    values = {"title": book.title, "author": book.author,
              "price": str(book.price), "quantity": str(book.quantity),
              "year": "" if book.year is None else str(book.year),
              "category_id": str(book.category_id)}
    errors = {}
    if request.method == "POST":
        values, errors = read_book_form(request.form)
        if not errors:
            fill_book(book, values)
            db.session.commit()
            flash(f"Đã cập nhật sách “{book.title}”.", "success")
            return redirect(url_for("book_list", category_id=book.category_id))
    return render_template("book_form.html", book=book, categories=categories,
                           values=values, errors=errors)


@app.post("/sach/<int:book_id>/xoa")
def book_delete(book_id):
    book = db.get_or_404(Book, book_id)
    category_id, title = book.category_id, book.title
    db.session.delete(book)
    db.session.commit()
    flash(f"Đã xoá sách “{title}”.", "success")
    return redirect(url_for("book_list", category_id=category_id))


if __name__ == "__main__":
    app.run(debug=True)