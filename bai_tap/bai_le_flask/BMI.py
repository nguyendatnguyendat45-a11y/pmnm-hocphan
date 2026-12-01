from flask import Flask, render_template, request

app = Flask(__name__)


def doc_so(text):
    """Chuyển chuỗi thành số, chấp nhận dấu phẩy (65,5). Sai -> None."""
    text = (text or "").strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def kiem_tra(text, ten, lo, hi):
    """Trả về (giá trị, lỗi)."""
    so = doc_so(text)
    if so is None:
        return None, f"Lỗi ô {ten}: Vui lòng nhập một số."
    if not (lo <= so <= hi):
        return None, f"Lỗi ô {ten}: Giá trị phải từ {lo} đến {hi}."
    return so, None


def phan_loai(bmi):
    """Chuẩn người châu Á."""
    if bmi < 18.5:
        return "Thiếu cân", "vang"
    if bmi < 23:
        return "Bình thường", "xanh"
    if bmi < 25:
        return "Thừa cân", "vang"
    return "Béo phì", "do"


@app.route("/", methods=["GET", "POST"])
def index():
    cao_raw = can_raw = ""
    loi_cao = loi_can = None
    ket_qua = None

    if request.method == "POST":
        cao_raw = request.form.get("chieu_cao", "")
        can_raw = request.form.get("can_nang", "")

        cao, loi_cao = kiem_tra(cao_raw, "chiều cao", 50, 250)
        can, loi_can = kiem_tra(can_raw, "cân nặng", 10, 300)

        if not loi_cao and not loi_can:
            m = cao / 100
            bmi = round(can / (m ** 2), 1)
            nhan, mau = phan_loai(bmi)
            ket_qua = {
                "bmi": bmi,
                "nhan": nhan,
                "mau": mau,
                "can_min": round(18.5 * m ** 2, 1),
                "can_max": round(22.9 * m ** 2, 1),
            }

    return render_template(
        "bmi.html",
        cao=cao_raw, can=can_raw,
        loi_cao=loi_cao, loi_can=loi_can,
        kq=ket_qua,
    )


if __name__ == "__main__":
    app.run(debug=True)