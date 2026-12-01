import hmac
import os
from datetime import date, timedelta
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request, session,
                   url_for)

app = Flask(__name__)

# session cần secret_key để ký cookie (chỉ minh hoạ, Chương 8 sẽ nói về bảo mật)
app.secret_key = os.environ.get("SECRET_KEY", "khoa-minh-hoa-chuong-5")
# Tích "Ghi nhớ đăng nhập" -> cookie có Expires (sống 7 ngày)
app.permanent_session_lifetime = timedelta(days=7)

# Chỉ minh hoạ, Chương 8 sẽ băm mật khẩu
USERS = {"admin": "admin123", "an": "an123456"}


# ---------------------------------------------------------------
# Biến dùng chung cho mọi template (base.html, _navbar.html, _footer.html)
# ---------------------------------------------------------------
@app.context_processor
def inject_globals():
    return {
        "site_name": "MiniBlog",
        "current_year": date.today().year,
        "current_user": session.get("user"),
    }


@app.context_processor
def inject_helpers():
    def is_active(endpoint):
        return "active" if request.endpoint == endpoint else ""
    return {"is_active": is_active}


# ---------------------------------------------------------------
# Các trang mà _navbar.html đang trỏ tới (about, contact, hello).
# Thiếu route nào thì url_for('...') trong navbar báo BuildError.
# ---------------------------------------------------------------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    thong_tin = [
        ("Đơn vị", "MiniBlog - Blog minh hoạ học phần"),
        ("Người phụ trách", "Nhóm 1"),
        ("Email", "miniblog@example.com"),
        ("Điện thoại", "0123 456 789"),
        ("Địa chỉ", "Khoa Công nghệ Thông tin, Trường Đại học Khoa học, Đại học Huế"),
        ("Giờ làm việc", "Thứ 2 - Thứ 6, 7:30 - 17:00"),
    ]
    return render_template("contact.html", thong_tin=thong_tin)


@app.route("/hello/<name>")
def hello(name):
    return render_template("hello.html", name=name, skills=["Python", "Flask"])


# ---------------------------------------------------------------
# BÀI 4: ĐĂNG NHẬP, ĐĂNG XUẤT
# ---------------------------------------------------------------
def login_required(view):
    """Chỉ cho vào khi đã đăng nhập, ngược lại chuyển về /login."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            flash("Vui lòng đăng nhập để tiếp tục.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    # Đã đăng nhập mà vào /login -> về /
    if "user" in session:
        return redirect(url_for("home"))

    # Khi sai chỉ giữ lại tên đăng nhập (và ô ghi nhớ), KHÔNG giữ mật khẩu
    values = {"username": "", "remember": False}

    if request.method == "POST":
        values["username"] = request.form.get("username", "")
        values["remember"] = bool(request.form.get("remember"))

        username = values["username"].strip()        # "an " vẫn đúng
        password = request.form.get("password", "")  # mật khẩu thì không strip

        expected = USERS.get(username)               # "An" != "an" (phân biệt hoa thường)
        if expected is not None and hmac.compare_digest(
                expected.encode(), password.encode()):
            session.clear()
            session["user"] = username
            session.permanent = values["remember"]   # True -> cookie có Expires
            flash(f"Đăng nhập thành công. Xin chào {username}!", "success")
            return redirect(url_for("home"))

        flash("Sai tên đăng nhập hoặc mật khẩu.", "danger")

    return render_template("login.html", values=values)


@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")


@app.route("/logout", methods=["POST"])
def logout():
    if "user" in session:
        session.clear()
        flash("Bạn đã đăng xuất.", "info")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)