
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

db=SQLAlchemy(model_class=Base)
app=Flask(__name__)
app.config["SECRET_KEY"]="dev-chi-dung-de-phat-trien"
app.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///data.db"
db.init_app(app)

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

class Student(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    mssv: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    gpa: Mapped[float] = mapped_column(default=0.0)

    def __repr__(self):
        return f"<Student(mssv={self.mssv} {self.name})>"
with app.app_context():
    db.create_all()

from sqlalchemy import func


@app.get("/them-mau")
def add_sample():
    total = db.session.scalar(
        db.select(func.count(Student.id)))
    if total > 0:
        return f"Đã có {total} sinh viên, không thêm nữa."
    an = Student(mssv="23T1020001",
                 name="Nguyễn Văn An", gpa=8.5)
    before = an.id              # chưa ghi xuống CSDL
    db.session.add(an)          # đưa vào "giỏ" chờ ghi
    db.session.add_all([
        Student(mssv="23T1020002", name="Trần Thị Bình", gpa=6.8),
        Student(mssv="23T1020003", name="Lê Hoàng Cường", gpa=9.1),
        Student(mssv="23T1020004", name="Phạm Minh Dũng", gpa=4.5),
        Student(mssv="23T1020005", name="Hoàng Thu Hà", gpa=7.4),
    ])
    db.session.commit()         # ghi thật sự
    return (f"Đã thêm 5 sinh viên. id của An: "
            f"trước commit = {before}, "
            f"sau commit = {an.id}")

@app.get("/thu-truy-van")
def try_queries():
    if db.session.scalar(
            db.select(func.count(Student.id))) == 0:
        return render_template("ThuTruyVan.html", empty=True)

    results = []

    # 1. get theo khóa chính
    results.append({
        "title": "1. get(3)",
        "code": "db.session.get(Student, 3)",
        "kind": "one",
        "data": db.session.get(Student, 3),
    })

    # 2. get với id không tồn tại -> None
    results.append({
        "title": "2. get(99)",
        "code": "db.session.get(Student, 99)",
        "kind": "one",
        "data": db.session.get(Student, 99),
    })

    # 3. Tất cả
    everyone = db.session.execute(
        db.select(Student)).scalars().all()
    results.append({
        "title": "3. Tất cả sinh viên",
        "code": "db.select(Student)",
        "kind": "many",
        "data": everyone,
    })

    # 4. Lọc + sắp xếp
    stmt = (db.select(Student)
            .where(Student.gpa >= 8)
            .order_by(Student.gpa.desc()))
    results.append({
        "title": "4. Điểm >= 8, sắp giảm dần",
        "code": "db.select(Student).where(Student.gpa >= 8)"
                ".order_by(Student.gpa.desc())",
        "kind": "many",
        "data": db.session.execute(stmt).scalars().all(),
    })

    # 5. filter_by
    results.append({
        "title": "5. Tìm theo MSSV 23T1020002",
        "code": 'db.select(Student).filter_by(mssv="23T1020002")',
        "kind": "one",
        "data": db.session.scalar(
            db.select(Student).filter_by(mssv="23T1020002")),
    })

    # 6. Hàm tổng hợp
    count = db.session.scalar(
        db.select(func.count(Student.id)))
    avg = db.session.scalar(db.select(func.avg(Student.gpa)))
    results.append({
        "title": "6. Thống kê",
        "code": "func.count(Student.id), func.avg(Student.gpa)",
        "kind": "text",
        "data": f"Số SV: {count}, điểm TB: {avg:.2f}",
    })

    return render_template("ThuTruyVan.html", results=results)


@app.get("/sinh-vien")
def student_list():
    students = db.session.execute(
        db.select(Student).order_by(Student.id)).scalars().all()
    return render_template("DanhSach.html", students=students)