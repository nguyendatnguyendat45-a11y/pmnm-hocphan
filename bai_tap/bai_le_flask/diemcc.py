from decimal import Decimal, ROUND_HALF_UP

from flask import Flask, render_template, request

app = Flask(__name__)
FIELDS = [
    ("cc", "CC", Decimal("0.1")),
    ("gk", "GK", Decimal("0.3")),
    ("ck", "CK", Decimal("0.6")),
]

def check_score(text):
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


@app.route("/", methods=["GET", "POST"])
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


if __name__ == "__main__":
    app.run(debug=True)