import hmac
import math
import os
import re
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request, session,
                   url_for)

app = Flask(__name__)

# session cần secret_key để ký cookie. Chỉ minh hoạ - Chương 8 sẽ nói về bảo mật.
app.secret_key = os.environ.get("SECRET_KEY", "khoa-minh-hoa-chuong-5")
# Tích "Ghi nhớ đăng nhập" -> cookie có Expires (sống 7 ngày)
app.permanent_session_lifetime = timedelta(days=7)

# ---------------------------------------------------------------
# DANH SÁCH BÀI TẬP: menu và trang chủ đều đọc từ đây.
# Muốn thêm bài mới: thêm 1 dòng ở đây + viết 1 route + 1 template.
# (endpoint = tên hàm route, tiêu đề, mô tả, icon Bootstrap Icons)
# ---------------------------------------------------------------
BAI_TAP = [
    ("calculator", "Bài 1 · Máy tính cơ bản",
     "Nhập hai số và chọn phép toán + − × ÷ để tính kết quả.", "bi-calculator"),
    ("diem", "Bài 2 · Tính điểm học phần",
     "Nhập điểm chuyên cần, giữa kỳ, cuối kỳ để ra điểm tổng và điểm chữ.",
     "bi-mortarboard"),
    ("bmi", "Bài 3 · Tính chỉ số BMI",
     "Nhập chiều cao, cân nặng để tính BMI và phân loại theo chuẩn người châu Á.",
     "bi-heart-pulse"),
    ("login", "Bài 4 · Tài khoản",
     "Đăng ký, đăng nhập, ghi nhớ đăng nhập, trang cá nhân và đăng xuất bằng session.",
     "bi-person-lock"),
]


@app.context_processor
def inject_menu():
    def is_active(endpoint):
        return "active" if request.endpoint == endpoint else ""
    return {"bai_tap": BAI_TAP, "is_active": is_active,
            "current_user": session.get("user")}


@app.route("/")
def home():
    return render_template("home.html")


# ===============================================================
# BÀI 1: MÁY TÍNH CƠ BẢN
# ===============================================================
OPS = ["+", "-", "*", "/"]


def parse_number(text):
    """Chuỗi -> số thực. Chấp nhận dấu phẩy (2,5). Không hợp lệ -> None."""
    text = text.strip().replace(",", ".")
    if not text:
        return None
    try:
        num = float(text)
    except ValueError:
        return None
    return num if math.isfinite(num) else None


def fmt(num):
    """10.0 -> '10', 3.5 -> '3.5'"""
    return str(int(num)) if num == int(num) else str(num)


@app.route("/calculator", methods=["GET", "POST"])
def calculator():
    values, errors = {"a": "", "op": "+", "b": ""}, {}
    result = None

    if request.method == "POST":
        values["a"] = request.form.get("a", "")
        values["op"] = request.form.get("op", "")
        values["b"] = request.form.get("b", "")

        a = parse_number(values["a"])
        b = parse_number(values["b"])

        if a is None:
            errors["a"] = "Vui lòng nhập một số."
        if b is None:
            errors["b"] = "Vui lòng nhập một số."
        if values["op"] not in OPS:
            errors["op"] = "Phép toán không hợp lệ."

        if not errors:
            op = values["op"]
            if op == "/" and b == 0:
                errors["b"] = "Không thể chia cho 0."
            else:
                if op == "+":
                    r = a + b
                elif op == "-":
                    r = a - b
                elif op == "*":
                    r = a * b
                else:
                    r = a / b
                result = f"{fmt(a)} {op} {fmt(b)} = {fmt(r)}"

    return render_template("calculator.html", values=values, errors=errors,
                           result=result, ops=OPS)


# ===============================================================
# BÀI 2: TÍNH ĐIỂM HỌC PHẦN
# ===============================================================
# (tên ô, nhãn hiển thị, trọng số)
FIELDS = [
    ("cc", "CC", Decimal("0.1")),  # chuyên cần 10%
    ("gk", "GK", Decimal("0.3")),  # giữa kỳ 30%
    ("ck", "CK", Decimal("0.6")),  # cuối kỳ 60%
]


def check_score(text):
    """Hàm kiểm tra DÙNG CHUNG cho cả 3 ô.
    Trả về (điểm, None) nếu hợp lệ, hoặc (None, thông báo lỗi)."""
    text = text.strip().replace(",", ".")
    try:
        score = Decimal(text)
    except Exception:
        return None, "Vui lòng nhập một số."
    if not score.is_finite():
        return None, "Vui lòng nhập một số."
    if score < 0 or score > 10:
        return None, "Điểm phải từ 0 đến 10."
    return score, None


def letter_grade(score):
    if score >= Decimal("8.5"):
        return "A"
    if score >= Decimal("7.0"):
        return "B"
    if score >= Decimal("5.5"):
        return "C"
    if score >= Decimal("4.0"):
        return "D"
    return "F"


@app.route("/diem", methods=["GET", "POST"])
def diem():
    values = {name: "" for name, _, _ in FIELDS}
    errors = {}
    result = None

    if request.method == "POST":
        scores = {}
        for name, _, _ in FIELDS:
            values[name] = request.form.get(name, "")
            score, err = check_score(values[name])
            if err:
                errors[name] = err
            else:
                scores[name] = score

        if not errors:
            total = sum(scores[name] * weight for name, _, weight in FIELDS)
            total = total.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

            if scores["ck"] < 1:
                result = f"{total} · F (điểm liệt)"
            else:
                result = f"{total} · {letter_grade(total)}"

    return render_template("diem.html", fields=FIELDS, values=values,
                           errors=errors, result=result)


# ===============================================================
# BÀI 3: TÍNH CHỈ SỐ BMI
# ===============================================================
def check_range(text, lo, hi):
    """Hàm kiểm tra DÙNG CHUNG cho ô chiều cao và cân nặng (dùng lại parse_number của Bài 1).
    Trả về (giá trị, None) nếu hợp lệ, hoặc (None, thông báo lỗi)."""
    num = parse_number(text)
    if num is None:
        return None, "Vui lòng nhập một số."
    if not lo <= num <= hi:
        return None, f"Giá trị phải từ {lo} đến {hi}."
    return num, None


def bmi_label(bmi_value):
    """Phân loại theo chuẩn người châu Á -> (nhãn, màu của khung kết quả)."""
    if bmi_value < 18.5:
        return "Thiếu cân", "warn"
    if bmi_value < 23:
        return "Bình thường", "pass"
    if bmi_value < 25:
        return "Thừa cân", "warn"
    return "Béo phì", "fail"


@app.route("/bmi", methods=["GET", "POST"])
def bmi():
    values, errors = {"cao": "", "can": ""}, {}
    result = None

    if request.method == "POST":
        values["cao"] = request.form.get("cao", "")
        values["can"] = request.form.get("can", "")

        cao, err = check_range(values["cao"], 50, 250)
        if err:
            errors["cao"] = err
        can, err = check_range(values["can"], 10, 300)
        if err:
            errors["can"] = err

        if not errors:
            m = cao / 100
            chi_so = round(can / (m ** 2), 1)
            label, color = bmi_label(chi_so)
            result = {
                "bmi": chi_so,
                "label": label,
                "color": color,
                "can_min": round(18.5 * m ** 2, 1),
                "can_max": round(22.9 * m ** 2, 1),
            }

    return render_template("bmi.html", values=values, errors=errors,
                           result=result)


# ===============================================================
# BÀI 4: ĐĂNG NHẬP, ĐĂNG XUẤT
# ===============================================================
# Chỉ minh hoạ, Chương 8 sẽ băm mật khẩu.
USERS = {"admin": "admin123", "an": "an123456"}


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

        username = values["username"].strip()      # "an " vẫn đúng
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


USERNAME_RE = re.compile(r"^[a-z0-9_]+$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.route("/register", methods=["GET", "POST"])
def register():
    # Đã đăng nhập mà vào /register -> về /
    if "user" in session:
        return redirect(url_for("home"))

    # Khi sai chỉ giữ lại tên đăng nhập, email và ô đồng ý, KHÔNG giữ mật khẩu
    values = {"username": "", "email": "", "agree": False}
    errors = {}

    if request.method == "POST":
        values["username"] = request.form.get("username", "").strip()
        values["email"] = request.form.get("email", "").strip()
        values["agree"] = bool(request.form.get("agree"))
        password = request.form.get("password", "")   # mật khẩu thì không strip
        confirm = request.form.get("confirm", "")
        username, email = values["username"], values["email"]

        if not username:
            errors["username"] = "Vui lòng nhập tên đăng nhập."
        elif not 4 <= len(username) <= 20:
            errors["username"] = "Tên đăng nhập phải từ 4 đến 20 ký tự."
        elif not USERNAME_RE.fullmatch(username):
            errors["username"] = ("Tên đăng nhập chỉ gồm chữ thường không dấu, "
                                  "số và dấu gạch dưới (_).")
        elif username in USERS:
            errors["username"] = "Tên đăng nhập đã được sử dụng."

        if not email:
            errors["email"] = "Vui lòng nhập email."
        elif not EMAIL_RE.fullmatch(email):
            errors["email"] = "Email không đúng định dạng."

        if not password:
            errors["password"] = "Vui lòng nhập mật khẩu."
        elif len(password) < 8:
            errors["password"] = "Mật khẩu tối thiểu 8 ký tự."

        if confirm != password:
            errors["confirm"] = "Mật khẩu nhập lại không khớp."

        if not values["agree"]:
            errors["agree"] = "Bạn phải đồng ý với điều khoản."

        if not errors:
            USERS[username] = password    # chỉ lưu trong bộ nhớ, tắt server là mất
            flash("Đăng ký thành công. Hãy đăng nhập.", "success")
            return redirect(url_for("login"))

    return render_template("register.html", values=values, errors=errors)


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