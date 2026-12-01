# import csv
# import io

# from flask import Flask, jsonify, request, url_for, abort, redirect, make_response
# from markupsafe import escape
# from werkzeug.exceptions import NotFound

# app = Flask(__name__)
# app.json.ensure_ascii = False

# STUDENTS = {
#     "23T1020001": {"name": "Nguyễn Văn An", "lop": "K47A",
#                    "scores": {"PMMNM": 8.5, "CSDL": 7.0, "MMT": 9.0}},

#     "23T1020002": {"name": "Trần Thị Bình", "lop": "K47A",
#                    "scores": {"PMMNM": 6.0, "CSDL": 5.5, "MMT": 7.0}},

#     "23T1020003": {"name": "Lê Hoàng Cường", "lop": "K47B",
#                    "scores": {"PMMNM": 9.5, "CSDL": 9.0}},

#     "23T1020004": {"name": "Phạm Minh Dũng", "lop": "K47B",
#                    "scores": {"PMMNM": 4.0, "CSDL": 3.5, "MMT": 5.0}},

#     "23T1020005": {"name": "Hoàng Thu Hà", "lop": "K47A",
#                    "scores": {}},

#     "23T1020006": {"name": "Võ Quốc Khánh", "lop": "K47C",
#                    "scores": {"PMMNM": 7.5, "MMT": 8.0}},
# }

# STYLE = """
# :root {
#   --green: #2e8b57;
#   --green-dark: #1f6b43;
#   --green-soft: #e8f5ee;
#   --text: #1f2933;
#   --muted: #7b8794;
#   --border: #e4e7eb;
#   --bg: #f1f5f4;
#   --shadow: 0 4px 14px rgba(31, 107, 67, .10);
# }
# * { box-sizing: border-box; }
# body {
#   margin: 0;
#   font-family: "Segoe UI", Roboto, Arial, sans-serif;
#   color: var(--text);
#   background: linear-gradient(180deg, #e3f2ea 0, var(--bg) 260px) no-repeat, var(--bg);
#   line-height: 1.55;
#   -webkit-font-smoothing: antialiased;
# }
# a { color: var(--green-dark); text-decoration: none; transition: color .15s; }
# a:hover { text-decoration: underline; }

# .topbar {
#   background: linear-gradient(120deg, #1f6b43, #2e8b57 60%, #3aa56b);
#   box-shadow: 0 3px 12px rgba(0, 0, 0, .18);
#   position: sticky; top: 0; z-index: 10;
# }
# .topbar .inner {
#   max-width: 980px; margin: 0 auto; padding: 0 20px;
#   display: flex; align-items: center; justify-content: space-between;
# }
# .brand { color: #fff; font-weight: 700; font-size: 19px; padding: 14px 0; letter-spacing: .3px; }
# .brand:hover { text-decoration: none; }
# .nav { display: flex; gap: 4px; }
# .nav a {
#   color: #e8f5ee; padding: 8px 14px; border-radius: 8px; font-size: 14px;
#   transition: background .15s;
# }
# .nav a:hover { background: rgba(255, 255, 255, .2); text-decoration: none; }

# .container { max-width: 980px; margin: 28px auto; padding: 0 20px; }
# .panel {
#   background: #fff; border: 1px solid var(--border); border-radius: 16px;
#   padding: 28px; box-shadow: var(--shadow);
# }
# h1 { margin: 0 0 18px; font-size: 27px; letter-spacing: -.2px; }
# h2 { margin: 26px 0 10px; font-size: 18px; }

# .cards { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 22px; }
# .card {
#   flex: 1; min-width: 210px; padding: 20px 22px; border-radius: 14px;
#   background: linear-gradient(135deg, #e8f5ee, #d2ecdd);
#   border: 1px solid #c4e4d2; transition: transform .15s, box-shadow .15s;
# }
# .card:hover { transform: translateY(-3px); box-shadow: var(--shadow); }
# .card span { display: block; color: #4b6b5a; font-size: 14px; }
# .card strong { font-size: 38px; color: var(--green-dark); line-height: 1.2; }

# .actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 18px; }
# .btn {
#   display: inline-block; background: var(--green); color: #fff !important;
#   padding: 9px 18px; border-radius: 10px; font-size: 14px; font-weight: 600;
#   border: 1px solid var(--green); cursor: pointer; font-family: inherit;
#   transition: background .15s, transform .1s;
# }
# .btn:hover { background: var(--green-dark); text-decoration: none; }
# .btn:active { transform: scale(.97); }
# .btn.alt { background: #fff; color: var(--green-dark) !important; }
# .btn.alt:hover { background: var(--green-soft); }

# .searchbox { display: flex; gap: 10px; margin-bottom: 20px; }
# .searchbox input {
#   flex: 1; padding: 11px 16px; font-size: 15px; font-family: inherit;
#   border: 1.5px solid var(--border); border-radius: 10px; outline: none;
#   transition: border-color .15s, box-shadow .15s; background: #fafcfb;
# }
# .searchbox input:focus {
#   border-color: var(--green); background: #fff;
#   box-shadow: 0 0 0 4px rgba(46, 139, 87, .15);
# }
# .summary { margin: 4px 0 14px; color: #3e4c59; }

# .results { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
# .results a {
#   display: flex; align-items: center; gap: 14px; padding: 12px 16px;
#   border: 1px solid var(--border); border-radius: 12px; background: #fff;
#   color: var(--text); transition: border-color .15s, box-shadow .15s, transform .15s;
# }
# .results a:hover {
#   border-color: var(--green); box-shadow: var(--shadow);
#   transform: translateX(3px); text-decoration: none;
# }
# .r-info { flex: 1; display: flex; flex-direction: column; }
# .r-info small { color: var(--muted); }

# .avatar {
#   width: 42px; height: 42px; border-radius: 50%; flex-shrink: 0;
#   display: inline-flex; align-items: center; justify-content: center;
#   background: linear-gradient(135deg, #2e8b57, #3aa56b); color: #fff;
#   font-weight: 700; font-size: 15px;
# }
# .avatar.big { width: 64px; height: 64px; font-size: 22px; }
# .profile { display: flex; align-items: center; gap: 16px; margin-bottom: 18px; }
# .profile h1 { margin: 0; }

# .filter { margin-bottom: 18px; display: flex; gap: 8px; flex-wrap: wrap; }
# .filter a {
#   padding: 7px 18px; border: 1px solid var(--border); border-radius: 999px;
#   background: #fff; color: var(--text); font-size: 14px;
#   transition: border-color .15s, background .15s;
# }
# .filter a:hover { border-color: var(--green); text-decoration: none; }
# .filter a.active { background: var(--green); border-color: var(--green); color: #fff; }

# .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }
# table { border-collapse: collapse; width: 100%; }
# th, td { padding: 12px 16px; text-align: left; border-bottom: 1px solid var(--border); }
# th {
#   background: var(--green-soft); color: var(--green-dark);
#   font-size: 13px; text-transform: uppercase; letter-spacing: .5px;
# }
# tr:last-child td { border-bottom: none; }
# tr:nth-child(even) td { background: #fafcfb; }
# tr:hover td { background: var(--green-soft); }
# .muted { color: var(--muted); }

# .badge {
#   display: inline-block; padding: 3px 12px; border-radius: 999px;
#   font-size: 13px; font-weight: 600;
# }
# .b-gioi { background: #d7f5e3; color: #146c3a; }
# .b-kha  { background: #dbeafe; color: #1e55a8; }
# .b-tb   { background: #fef3c7; color: #8a5a00; }
# .b-yeu  { background: #fee2e2; color: #a12a2a; }
# .b-none { background: #eceff1; color: var(--muted); }

# .info {
#   display: grid; grid-template-columns: 120px 1fr; row-gap: 10px;
#   background: #fafcfb; border: 1px solid var(--border); border-radius: 12px;
#   padding: 16px 20px; margin: 0 0 8px;
# }
# .info dt { color: var(--muted); }
# .info dd { margin: 0; font-weight: 600; }

# .empty {
#   background: #fff5f5; border: 1px solid #f5c2c2; color: #a12a2a;
#   padding: 14px 18px; border-radius: 10px;
# }
# .back { margin-top: 22px; }
# .footer { text-align: center; color: var(--muted); font-size: 13px; margin: 26px 0; }
# @media (max-width: 560px) {
#   .panel { padding: 18px; }
#   .searchbox { flex-direction: column; }
#   .info { grid-template-columns: 100px 1fr; }
# }
# """


# def tinh_diem_tb(scores):
#     if not scores:
#         return None
#     return round(sum(scores.values()) / len(scores), 2)


# def xep_loai(diem_tb):
#     if diem_tb is None:
#         return "—"
#     if diem_tb >= 8.0:
#         return "Giỏi"
#     if diem_tb >= 6.5:
#         return "Khá"
#     if diem_tb >= 5.0:
#         return "Trung bình"
#     return "Yếu"


# def build_student(mssv, sv):
#     tb = tinh_diem_tb(sv["scores"])
#     return {
#         "mssv": mssv,
#         "name": sv["name"],
#         "lop": sv["lop"],
#         "scores": sv["scores"],
#         "diem_tb": tb,
#         "xep_loai": xep_loai(tb),
#     }


# def danh_sach_lop():
#     return sorted({sv["lop"] for sv in STUDENTS.values()})


# def hien_thi_diem(tb):
#     if tb is None:
#         return '<span class="muted">—</span>'
#     return str(tb)


# def badge(loai):
#     mau = {"Giỏi": "b-gioi", "Khá": "b-kha", "Trung bình": "b-tb", "Yếu": "b-yeu"}
#     return f'<span class="badge {mau.get(loai, "b-none")}">{loai}</span>'


# def chu_cai_dau(ten):
#     tu = ten.split()
#     if not tu:
#         return "?"
#     if len(tu) == 1:
#         return tu[0][0].upper()
#     return (tu[0][0] + tu[-1][0]).upper()


# def search_form(q=""):
#     return f"""
# <form class="searchbox" action="{url_for('search')}" method="get">
#   <input type="text" name="q" value="{escape(q)}" placeholder="Nhập họ tên hoặc MSSV..." autocomplete="off">
#   <button class="btn" type="submit">🔍 Tìm kiếm</button>
# </form>"""


# def page(title, body):
#     return f"""<!doctype html>
# <html lang="vi">
# <head>
# <meta charset="utf-8">
# <meta name="viewport" content="width=device-width, initial-scale=1">
# <title>{title}</title>
# <style>{STYLE}</style>
# </head>
# <body>
# <header class="topbar">
#   <div class="inner">
#     <a class="brand" href="{url_for('index')}">📘 Sổ điểm</a>
#     <nav class="nav">
#       <a href="{url_for('index')}">Trang chủ</a>
#       <a href="{url_for('student_list')}">Sinh viên</a>
#       <a href="{url_for('search')}">Tìm kiếm</a>
#       <a href="{url_for('api_students')}">API</a>
#     </nav>
#   </div>
# </header>
# <main class="container">
# <div class="panel">
# {body}
# </div>
# <div class="footer">Bài tập tổng hợp · Chương 3 · Flask</div>
# </main>
# </body>
# </html>"""


# @app.route("/home")
# @app.route("/")
# def index():
#     total = len(STUDENTS)
#     so_lop = len(danh_sach_lop())
#     body = f"""
# <h1>Sổ điểm sinh viên</h1>
# <div class="cards">
#   <div class="card"><span>Tổng số sinh viên</span><strong>{total}</strong></div>
#   <div class="card"><span>Số lớp</span><strong>{so_lop}</strong></div>
# </div>
# {search_form()}
# <div class="actions">
#   <a class="btn" href="{url_for('student_list')}">/students</a>
#   <a class="btn alt" href="{url_for('api_students')}">/api/students</a>
# </div>"""
#     return page("Trang chủ", body)


# @app.route("/danh-sach")
# @app.route("/students")
# def student_list():
#     lop = request.args.get("lop", "").strip()
#     students = [build_student(m, sv) for m, sv in STUDENTS.items()]
#     if lop:
#         students = [s for s in students if s["lop"].lower() == lop.lower()]

#     cls = "active" if not lop else ""
#     links = [f'<a class="{cls}" href="{url_for("student_list")}">Tất cả</a>']
#     for l in danh_sach_lop():
#         cls = "active" if lop.lower() == l.lower() else ""
#         links.append(f'<a class="{cls}" href="{url_for("student_list", lop=l)}">{l}</a>')
#     thanh_loc = f'<div class="filter">{"".join(links)}</div>'

#     if students:
#         rows = ""
#         for s in students:
#             rows += (
#                 "<tr>"
#                 f'<td><a href="{url_for("student_detail", mssv=s["mssv"])}">{s["mssv"]}</a></td>'
#                 f'<td>{escape(s["name"])}</td>'
#                 f'<td>{s["lop"]}</td>'
#                 f'<td>{hien_thi_diem(s["diem_tb"])}</td>'
#                 f'<td>{badge(s["xep_loai"])}</td>'
#                 "</tr>"
#             )
#         ket_qua = ('<div class="table-wrap"><table><tr><th>MSSV</th><th>Họ tên</th>'
#                    f'<th>Lớp</th><th>Điểm TB</th><th>Xếp loại</th></tr>{rows}</table></div>')
#     else:
#         ket_qua = '<div class="empty">Không có sinh viên phù hợp.</div>'

#     body = (f"<h1>Danh sách sinh viên</h1>{thanh_loc}{ket_qua}"
#             f'<p class="back"><a href="{url_for("index")}">← Trang chủ</a></p>')
#     return page("Danh sách sinh viên", body)


# @app.route("/students/<mssv>")
# def student_detail(mssv):
#     sv = STUDENTS.get(mssv)
#     if sv is None:
#         abort(404, description=f"Không có sinh viên với MSSV = {mssv}.")
#     s = build_student(mssv, sv)

#     if s["scores"]:
#         rows = "".join(
#             f"<tr><td>{mon}</td><td>{diem}</td></tr>"
#             for mon, diem in s["scores"].items()
#         )
#         bang_diem = ('<div class="table-wrap"><table><tr><th>Học phần</th><th>Điểm</th></tr>'
#                      f'{rows}</table></div>')
#     else:
#         bang_diem = '<p class="muted">Chưa có điểm.</p>'

#     link_rut_gon = url_for("short_link", mssv=s["mssv"], _external=True)

#     body = f"""
# <div class="profile">
#   <span class="avatar big">{escape(chu_cai_dau(s["name"]))}</span>
#   <h1>{escape(s["name"])}</h1>
# </div>
# <dl class="info">
#   <dt>MSSV</dt><dd>{s["mssv"]}</dd>
#   <dt>Lớp</dt><dd><a href="{url_for("student_list", lop=s["lop"])}">{s["lop"]}</a></dd>
#   <dt>Điểm TB</dt><dd>{hien_thi_diem(s["diem_tb"])}</dd>
#   <dt>Xếp loại</dt><dd>{badge(s["xep_loai"])}</dd>
# </dl>
# <h2>Bảng điểm</h2>
# {bang_diem}
# <div class="actions">
#   <a class="btn" href="{url_for("export_csv", mssv=s["mssv"])}">⬇ Tải bảng điểm (CSV)</a>
# </div>
# <p class="muted">Link rút gọn: <a href="{url_for("short_link", mssv=s["mssv"])}">{link_rut_gon}</a></p>
# <p class="back"><a href="{url_for("student_list")}">← Danh sách</a></p>"""
#     return page(s["name"], body)


# @app.route("/students/<mssv>/export")
# def export_csv(mssv):
#     sv = STUDENTS.get(mssv)
#     if sv is None:
#         abort(404, description=f"Không có sinh viên với MSSV = {mssv}.")

#     buf = io.StringIO()
#     writer = csv.writer(buf, lineterminator="\n")
#     writer.writerow(["hoc_phan", "diem"])
#     for mon, diem in sv["scores"].items():
#         writer.writerow([mon, diem])

#     resp = make_response(buf.getvalue())
#     resp.headers["Content-Type"] = "text/csv; charset=utf-8"
#     resp.headers["Content-Disposition"] = f"attachment; filename=diem_{mssv}.csv"
#     return resp


# @app.route("/s/<mssv>")
# @app.route("/sv/<mssv>")
# def short_link(mssv):
#     return redirect(url_for("student_detail", mssv=mssv), code=301)


# @app.route("/search")
# def search():
#     q = request.args.get("q", "").strip()
#     form = search_form(q)

#     if not q:
#         ket_qua = '<p class="muted">Nhập họ tên hoặc MSSV để bắt đầu tìm kiếm.</p>'
#     else:
#         key = q.casefold()
#         found = [
#             build_student(m, sv) for m, sv in STUDENTS.items()
#             if key in sv["name"].casefold() or key in m.casefold()
#         ]
#         tom_tat = (f'<p class="summary">Tìm thấy <strong>{len(found)}</strong> '
#                    f'kết quả cho “{escape(q)}”</p>')
#         if found:
#             items = "".join(
#                 f'<li><a href="{url_for("student_detail", mssv=s["mssv"])}">'
#                 f'<span class="avatar">{escape(chu_cai_dau(s["name"]))}</span>'
#                 f'<span class="r-info"><strong>{escape(s["name"])}</strong>'
#                 f'<small>{s["mssv"]} · {s["lop"]}</small></span>'
#                 f'{badge(s["xep_loai"])}</a></li>'
#                 for s in found
#             )
#             ket_qua = f'{tom_tat}<ul class="results">{items}</ul>'
#         else:
#             ket_qua = f'{tom_tat}<div class="empty">Không có sinh viên phù hợp.</div>'

#     body = (f"<h1>Tìm kiếm sinh viên</h1>{form}{ket_qua}"
#             f'<p class="back"><a href="{url_for("index")}">← Trang chủ</a></p>')
#     return page("Tìm kiếm", body)


# @app.errorhandler(404)
# def not_found(e):
#     mo_ta = e.description
#     if mo_ta == NotFound.description:
#         mo_ta = "Không tìm thấy trang bạn yêu cầu."
#     body = (f'<h1>404 - Không tìm thấy</h1><div class="empty">{escape(mo_ta)}</div>'
#             f'<p class="back"><a href="{url_for("student_list")}">← Danh sách</a></p>')
#     return page("404", body), 404


# @app.route("/api/students")
# def api_students():
#     return jsonify([build_student(m, sv) for m, sv in STUDENTS.items()])


# if __name__ == "__main__":
#     app.run(debug=True, port=8000)
# index()
import csv
import io

from flask import (Flask, jsonify, request, url_for, abort, redirect,
                   make_response, render_template)
from werkzeug.exceptions import NotFound

app = Flask(__name__)
app.json.ensure_ascii = False

STUDENTS = {
    "23T1020001": {"name": "Nguyễn Văn An", "lop": "K47A",
                   "scores": {"PMMNM": 8.5, "CSDL": 7.0, "MMT": 9.0}},

    "23T1020002": {"name": "Trần Thị Bình", "lop": "K47A",
                   "scores": {"PMMNM": 6.0, "CSDL": 5.5, "MMT": 7.0}},

    "23T1020003": {"name": "Lê Hoàng Cường", "lop": "K47B",
                   "scores": {"PMMNM": 9.5, "CSDL": 9.0}},

    "23T1020004": {"name": "Phạm Minh Dũng", "lop": "K47B",
                   "scores": {"PMMNM": 4.0, "CSDL": 3.5, "MMT": 5.0}},

    "23T1020005": {"name": "Hoàng Thu Hà", "lop": "K47A",
                   "scores": {}},

    "23T1020006": {"name": "Võ Quốc Khánh", "lop": "K47C",
                   "scores": {"PMMNM": 7.5, "MMT": 8.0}},
}


def tinh_diem_tb(scores):
    if not scores:
        return None
    return round(sum(scores.values()) / len(scores), 2)


def xep_loai(diem_tb):
    if diem_tb is None:
        return "—"
    if diem_tb >= 8.0:
        return "Giỏi"
    if diem_tb >= 6.5:
        return "Khá"
    if diem_tb >= 5.0:
        return "Trung bình"
    return "Yếu"


def build_student(mssv, sv):
    tb = tinh_diem_tb(sv["scores"])
    return {
        "mssv": mssv,
        "name": sv["name"],
        "lop": sv["lop"],
        "scores": sv["scores"],
        "diem_tb": tb,
        "xep_loai": xep_loai(tb),
    }


def danh_sach_lop():
    return sorted({sv["lop"] for sv in STUDENTS.values()})


@app.template_filter("chu_cai_dau")
def chu_cai_dau(ten):
    tu = ten.split()
    if not tu:
        return "?"
    if len(tu) == 1:
        return tu[0][0].upper()
    return (tu[0][0] + tu[-1][0]).upper()


@app.route("/home")
@app.route("/")
def index():
    total = len(STUDENTS)
    so_lop = len(danh_sach_lop())
    return render_template("app.html", trang="index", total=total, so_lop=so_lop)


@app.route("/danh-sach")
@app.route("/students")
def student_list():
    lop = request.args.get("lop", "").strip()
    students = [build_student(m, sv) for m, sv in STUDENTS.items()]
    if lop:
        students = [s for s in students if s["lop"].lower() == lop.lower()]

    return render_template("app.html", trang="list", students=students,
                           lop=lop, ds_lop=danh_sach_lop())


@app.route("/students/<mssv>")
def student_detail(mssv):
    sv = STUDENTS.get(mssv)
    if sv is None:
        abort(404, description=f"Không có sinh viên với MSSV = {mssv}.")
    s = build_student(mssv, sv)

    link_rut_gon = url_for("short_link", mssv=s["mssv"], _external=True)

    return render_template("app.html", trang="detail", s=s,
                           link_rut_gon=link_rut_gon)


@app.route("/students/<mssv>/export")
def export_csv(mssv):
    sv = STUDENTS.get(mssv)
    if sv is None:
        abort(404, description=f"Không có sinh viên với MSSV = {mssv}.")

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["hoc_phan", "diem"])
    for mon, diem in sv["scores"].items():
        writer.writerow([mon, diem])

    resp = make_response(buf.getvalue())
    resp.headers["Content-Type"] = "text/csv; charset=utf-8"
    resp.headers["Content-Disposition"] = f"attachment; filename=diem_{mssv}.csv"
    return resp


@app.route("/s/<mssv>")
@app.route("/sv/<mssv>")
def short_link(mssv):
    return redirect(url_for("student_detail", mssv=mssv), code=301)


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    found = None

    if q:
        key = q.casefold()
        found = [
            build_student(m, sv) for m, sv in STUDENTS.items()
            if key in sv["name"].casefold() or key in m.casefold()
        ]

    return render_template("app.html", trang="search", q=q, found=found)


@app.errorhandler(404)
def not_found(e):
    mo_ta = e.description
    if mo_ta == NotFound.description:
        mo_ta = "Không tìm thấy trang bạn yêu cầu."
    return render_template("app.html", trang="404", mo_ta=mo_ta), 404


@app.route("/api/students")
def api_students():
    return jsonify([build_student(m, sv) for m, sv in STUDENTS.items()])


if __name__ == "__main__":
    app.run(debug=True, port=8000)