import math

from flask import Flask, render_template, request

app = Flask(__name__)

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


@app.route("/", methods=["GET", "POST"])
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


if __name__ == "__main__":
    app.run(debug=True)