import os, uuid
from datetime import datetime, date, time, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm, CSRFProtect
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, IntegerField, SelectField, RadioField
from wtforms.validators import DataRequired, InputRequired, Optional, Regexp, NumberRange, ValidationError, Length
from sqlalchemy import func, or_

app = Flask(__name__)
DB_PATH = os.path.join(app.root_path, 'instance', 'bookstore.db').replace('\\', '/')
print('CSDL dang dung:', DB_PATH)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-doi-khoa-nay'),
                  SQLALCHEMY_DATABASE_URI='sqlite:///' + DB_PATH, MAX_CONTENT_LENGTH=4 * 1024 * 1024)
COVER_DIR = os.path.join(app.static_folder, 'covers')
db = SQLAlchemy(app)
CSRFProtect(app)
C, S, I = db.Column, db.String, db.Integer

STATUSES = ['Chờ xác nhận', 'Đang giao', 'Hoàn tất', 'Đã huỷ']
FLOW = {'Chờ xác nhận': ['Đang giao', 'Đã huỷ'], 'Đang giao': ['Hoàn tất', 'Đã huỷ'], 'Hoàn tất': [], 'Đã huỷ': []}
STATUS_CLASS = {'Chờ xác nhận': 'warning text-dark', 'Đang giao': 'primary', 'Hoàn tất': 'success', 'Đã huỷ': 'secondary'}
SHIP_FEE, FREE_FROM, LOW = 20000, 200000, 5


# ------------------------------------------------------------ Models
class Category(db.Model):
    id = C(I, primary_key=True)
    name = C(S(100), unique=True, nullable=False)
    description = C(db.Text)
    books = db.relationship('Book', backref='category')


class Book(db.Model):
    id = C(I, primary_key=True)
    title, author = C(S(200), nullable=False), C(S(150), nullable=False)
    publisher, year = C(S(150)), C(I)
    price, stock = C(I, nullable=False), C(I, nullable=False, default=0)
    description, cover = C(db.Text), C(S(100))
    category_id = C(I, db.ForeignKey('category.id'), nullable=False)
    items = db.relationship('OrderItem', backref='book')


class Order(db.Model):
    id = C(I, primary_key=True)
    name, phone, address = C(S(100), nullable=False), C(S(15), nullable=False), C(S(255), nullable=False)
    email, note = C(S(120)), C(db.Text)
    payment = C(S(50), nullable=False)
    shipping_fee, total = C(I, nullable=False, default=0), C(I, nullable=False)
    status = C(S(20), nullable=False, default=STATUSES[0])
    created_at = C(db.DateTime, default=datetime.now)
    items = db.relationship('OrderItem', backref='order', cascade='all, delete-orphan')
    logs = db.relationship('OrderLog', backref='order', cascade='all, delete-orphan', order_by='OrderLog.at, OrderLog.id')


class OrderItem(db.Model):
    id = C(I, primary_key=True)
    order_id, book_id = C(I, db.ForeignKey('order.id'), nullable=False), C(I, db.ForeignKey('book.id'), nullable=False)
    qty, unit_price = C(I, nullable=False), C(I, nullable=False)  # unit_price = giá lúc đặt


class OrderLog(db.Model):
    id = C(I, primary_key=True)
    order_id = C(I, db.ForeignKey('order.id'), nullable=False)
    status, note = C(S(20), nullable=False), C(S(100))
    at = C(db.DateTime, default=datetime.now)


# ------------------------------------------------------------ Forms
def unique_name(model, col, field, owner, msg):
    q = model.query.filter(func.lower(col) == field.data.strip().lower())
    if owner:
        q = q.filter(model.id != owner.id)
    if q.first():
        raise ValidationError(msg)


class CheckoutForm(FlaskForm):
    name = StringField('Họ tên', validators=[DataRequired('Vui lòng nhập họ tên.'), Length(max=100)])
    phone = StringField('Số điện thoại', validators=[DataRequired('Vui lòng nhập số điện thoại.'),
                        Regexp(r'^0\d{9}$', message='Số điện thoại gồm 10 chữ số, bắt đầu bằng 0.')])
    email = StringField('Email', validators=[Optional(), Regexp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', message='Email không đúng định dạng.')])
    address = StringField('Địa chỉ giao hàng', validators=[DataRequired('Vui lòng nhập địa chỉ.'), Length(max=255)])
    note = TextAreaField('Ghi chú')
    payment = RadioField('Thanh toán', choices=[('Tiền mặt khi nhận hàng',) * 2, ('Chuyển khoản',) * 2],
                         default='Tiền mặt khi nhận hàng')


class BookForm(FlaskForm):
    title = StringField('Tên sách', validators=[DataRequired('Vui lòng nhập tên sách.'), Length(max=200)])
    author = StringField('Tác giả', validators=[DataRequired('Vui lòng nhập tác giả.')])
    publisher = StringField('Nhà xuất bản', validators=[Optional()])
    category_id = SelectField('Danh mục', coerce=int, validators=[DataRequired()])
    year = IntegerField('Năm xuất bản', validators=[Optional(), NumberRange(min=1900, message='Năm từ 1900.')])
    price = IntegerField('Giá (đồng)', validators=[InputRequired('Vui lòng nhập giá.'), NumberRange(min=1000, message='Giá tối thiểu 1.000 đ.')])
    stock = IntegerField('Tồn kho', validators=[InputRequired('Vui lòng nhập tồn kho.'), NumberRange(min=0, message='Tồn kho không âm.')])
    description = TextAreaField('Mô tả')
    cover = FileField('Ảnh bìa', validators=[FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Chỉ nhận JPG, PNG, WEBP.')])

    def __init__(self, *a, book=None, **kw):
        super().__init__(*a, **kw)
        self.book = book

    def validate_title(self, f):
        unique_name(Book, Book.title, f, self.book, 'Tên sách đã tồn tại.')

    def validate_year(self, f):
        if f.data and f.data > date.today().year:
            raise ValidationError(f'Năm không quá {date.today().year}.')

    def validate_cover(self, f):
        if f.data and getattr(f.data, 'filename', ''):
            f.data.seek(0, 2)
            size, _ = f.data.tell(), f.data.seek(0)
            if size > 2 * 1024 * 1024:
                raise ValidationError('Ảnh tối đa 2 MB.')


class CategoryForm(FlaskForm):
    name = StringField('Tên', validators=[DataRequired('Vui lòng nhập tên danh mục.'), Length(max=100)])
    description = TextAreaField('Mô tả')

    def __init__(self, *a, cat=None, **kw):
        super().__init__(*a, **kw)
        self.cat = cat

    def validate_name(self, f):
        unique_name(Category, Category.name, f, self.cat, 'Danh mục đã tồn tại.')


# ------------------------------------------------------------ Helpers
@app.template_filter('vnd')
def vnd(n):
    return f'{int(n or 0):,}'.replace(',', '.') + ' đ'


@app.template_filter('dt')
def dt(d, fmt='%d/%m/%Y %H:%M'):
    return d.strftime(fmt) if d else ''


@app.context_processor
def inject():
    d = dict(cart_count=sum(session.get('cart', {}).values()), status_class=STATUS_CLASS, statuses=STATUSES, flow=FLOW)
    if request.path.startswith('/admin'):
        d['pending'] = Order.query.filter_by(status=STATUSES[0]).count()
    return d


def back(default):
    n = request.form.get('next', '')
    return redirect(n if n.startswith('/') and not n.startswith('//') else default)


def paginate(query, per_page):
    return query.paginate(page=request.args.get('page', 1, type=int), per_page=per_page, error_out=False)


def search_books():
    """Lọc theo từ khoá (tên/tác giả) và danh mục, dùng chung cho trang bán hàng và quản trị."""
    q, cid = request.args.get('q', '').strip(), request.args.get('category', type=int)
    query = Book.query
    if q:
        query = query.filter(or_(Book.title.ilike(f'%{q}%'), Book.author.ilike(f'%{q}%')))
    if cid:
        query = query.filter_by(category_id=cid)
    return query.order_by(Book.id.desc()), q, cid


def drop_cover(b):
    if b.cover:
        try:
            os.remove(os.path.join(COVER_DIR, b.cover))
        except OSError:
            pass


def cart_lines():
    cart = session.get('cart', {})
    books = {b.id: b for b in Book.query.filter(Book.id.in_([int(k) for k in cart]))} if cart else {}
    return [dict(book=books[int(k)], qty=q, amount=books[int(k)].price * q) for k, q in cart.items() if int(k) in books]


# ------------------------------------------------------------ Phần A: bán hàng
@app.route('/')
def home():
    return redirect(url_for('books'))


@app.route('/books')
def books():
    query, q, cid = search_books()
    return render_template('books.html', pag=paginate(query, 9), q=q, cid=cid, here=request.full_path.rstrip('?'),
                           categories=Category.query.order_by(Category.name).all())


@app.route('/books/<int:id>')
def book_detail(id):
    b = db.get_or_404(Book, id)
    have = session.get('cart', {}).get(str(id), 0)
    return render_template('book_detail.html', book=b, have=have, maxq=b.stock - have)


@app.post('/cart/add/<int:id>')
def cart_add(id):
    b = db.get_or_404(Book, id)
    try:
        qty = int(request.form.get('qty', '1'))
    except ValueError:
        qty = 0
    cart = session.get('cart', {})
    have = cart.get(str(id), 0)
    if 1 <= qty <= b.stock - have:
        session['cart'] = {**cart, str(id): have + qty}
        flash(f'Đã thêm {qty} × {b.title} vào giỏ hàng.', 'success')
    else:
        flash(f'Số lượng không hợp lệ (từ 1 đến {max(b.stock - have, 0)}).', 'danger')
    return back(url_for('books'))


@app.route('/cart')
def cart():
    lines = cart_lines()
    return render_template('cart.html', lines=lines, total=sum(l['amount'] for l in lines))


@app.post('/cart/<action>/<int:id>')
def cart_change(action, id):
    if action not in ('inc', 'dec', 'remove'):
        abort(404)
    cart, k = session.get('cart', {}), str(id)
    if k in cart:
        b = db.session.get(Book, id)
        if action == 'inc' and not (b and cart[k] < b.stock):
            flash('Đã đạt số lượng tồn kho tối đa.', 'warning')
        else:
            cart[k] += {'inc': 1, 'dec': -1, 'remove': -cart[k]}[action]
            if cart[k] <= 0:
                del cart[k]
        session['cart'] = cart
    return redirect(url_for('cart'))


@app.post('/cart/clear')
def cart_clear():
    session.pop('cart', None)
    flash('Đã xoá giỏ hàng.', 'info')
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    lines = cart_lines()
    if not lines:
        flash('Giỏ hàng trống, hãy chọn sách trước khi đặt hàng.', 'warning')
        return redirect(url_for('cart'))
    form = CheckoutForm()
    sub = sum(l['amount'] for l in lines)
    fee = 0 if sub >= FREE_FROM else SHIP_FEE
    if form.validate_on_submit():
        bad = [l['book'].title for l in lines if l['qty'] > l['book'].stock]
        if bad:
            flash('Không đủ hàng: ' + ', '.join(bad) + '. Vui lòng điều chỉnh giỏ hàng.', 'danger')
            return redirect(url_for('cart'))
        o = Order(name=form.name.data.strip(), phone=form.phone.data, email=form.email.data or None,
                  address=form.address.data.strip(), note=form.note.data, payment=form.payment.data,
                  shipping_fee=fee, total=sub + fee, logs=[OrderLog(status=STATUSES[0], note='Đặt hàng')])
        for l in lines:
            o.items.append(OrderItem(book=l['book'], qty=l['qty'], unit_price=l['book'].price))
            l['book'].stock -= l['qty']
        db.session.add(o)
        db.session.commit()
        session.pop('cart', None)
        flash('Đặt hàng thành công!', 'success')
        return redirect(url_for('order_done', id=o.id))
    return render_template('checkout.html', form=form, lines=lines, sub=sub, fee=fee)


@app.route('/orders/<int:id>')
def order_done(id):
    return render_template('order_done.html', o=db.get_or_404(Order, id))


# ------------------------------------------------------------ Phần B: quản trị
@app.route('/admin')
def admin():
    today = date.today()
    start = today - timedelta(days=6)
    # doanh thu = tổng Order.total của các đơn đã chuyển sang "Hoàn tất" kể từ mốc thời gian
    done = (db.session.query(func.date(OrderLog.at), func.sum(Order.total)).select_from(OrderLog)
            .join(Order, Order.id == OrderLog.order_id).filter(OrderLog.status == 'Hoàn tất'))
    month_start = datetime.combine(today.replace(day=1), time.min)
    rev = dict(done.filter(OrderLog.at >= datetime.combine(start, time.min)).group_by(func.date(OrderLog.at)).all())
    series = [(start + timedelta(days=i), rev.get((start + timedelta(days=i)).isoformat(), 0)) for i in range(7)]
    low = Book.query.filter(Book.stock <= LOW).order_by(Book.stock).all()
    stats = dict(books=db.session.query(func.count(Book.id)).scalar(), low=len(low),
                 pending=db.session.query(func.count(Order.id)).filter(Order.status == STATUSES[0]).scalar(),
                 revenue=done.with_entities(func.coalesce(func.sum(Order.total), 0)).filter(OrderLog.at >= month_start).scalar())
    return render_template('admin/dashboard.html', stats=stats, low=low, series=series, month=today.month,
                           mx=max([v for _, v in series] + [1]), recent=Order.query.order_by(Order.id.desc()).limit(5).all())


@app.route('/admin/books')
def admin_books():
    query, q, cid = search_books()
    stock = request.args.get('stock', '')
    cond = {'in': Book.stock > 0, 'low': Book.stock <= LOW, 'out': Book.stock == 0}.get(stock)
    if cond is not None:
        query = query.filter(cond)
    return render_template('admin/books.html', pag=paginate(query, 5), q=q, cid=cid, stock=stock,
                           categories=Category.query.order_by(Category.name).all())


@app.route('/admin/books/new', methods=['GET', 'POST'])
@app.route('/admin/books/<int:id>/edit', methods=['GET', 'POST'])
def admin_book_form(id=None):
    book = db.get_or_404(Book, id) if id else None
    form = BookForm(obj=book, book=book)
    form.category_id.choices = [(c.id, c.name) for c in Category.query.order_by(Category.name)]
    if form.validate_on_submit():
        b = book or Book()
        for k in ('title', 'author', 'publisher', 'year', 'category_id', 'price', 'stock', 'description'):
            setattr(b, k, getattr(form, k).data or None if k in ('publisher', 'year') else getattr(form, k).data)
        f = form.cover.data
        if f and getattr(f, 'filename', ''):
            name = uuid.uuid4().hex + os.path.splitext(f.filename)[1].lower()
            f.save(os.path.join(COVER_DIR, name))
            drop_cover(b)
            b.cover = name
        db.session.add(b)
        db.session.commit()
        flash('Đã lưu sách.', 'success')
        return redirect(url_for('admin_books'))
    return render_template('admin/book_form.html', form=form, book=book)


@app.post('/admin/books/<int:id>/delete')
def admin_book_delete(id):
    b = db.get_or_404(Book, id)
    if b.items:
        flash(f'Không thể xoá "{b.title}": sách đã có trong đơn hàng.', 'danger')
    else:
        drop_cover(b)
        db.session.delete(b)
        db.session.commit()
        flash('Đã xoá sách.', 'success')
    return redirect(url_for('admin_books'))


@app.route('/admin/categories', methods=['GET', 'POST'])
def admin_categories():
    cat = db.session.get(Category, request.args.get('edit', type=int) or 0)
    form = CategoryForm(obj=cat, cat=cat)
    if form.validate_on_submit():
        c = cat or Category()
        c.name, c.description = form.name.data.strip(), form.description.data
        db.session.add(c)
        db.session.commit()
        flash('Đã lưu danh mục.', 'success')
        return redirect(url_for('admin_categories'))
    rows = db.session.query(Category, func.count(Book.id)).outerjoin(Book).group_by(Category.id).order_by(Category.id).all()
    return render_template('admin/categories.html', form=form, rows=rows, cat=cat)


@app.post('/admin/categories/<int:id>/delete')
def admin_category_delete(id):
    c = db.get_or_404(Category, id)
    if c.books:
        flash(f'Không thể xoá "{c.name}": còn {len(c.books)} sách.', 'danger')
    else:
        db.session.delete(c)
        db.session.commit()
        flash('Đã xoá danh mục.', 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/orders')
def admin_orders():
    status, q = request.args.get('status', ''), request.args.get('q', '').strip()
    counts = dict(db.session.query(Order.status, func.count(Order.id)).group_by(Order.status).all())
    query = Order.query
    if status in STATUSES:
        query = query.filter_by(status=status)
    if q:
        cond = [Order.name.ilike(f'%{q}%'), Order.phone.ilike(f'%{q}%')] + ([Order.id == int(q.lstrip('#'))] if q.lstrip('#').isdigit() else [])
        query = query.filter(or_(*cond))
    n, total = query.with_entities(func.count(Order.id), func.coalesce(func.sum(Order.total), 0)).one()
    return render_template('admin/orders.html', pag=paginate(query.order_by(Order.id.desc()), 10), status=status, q=q,
                           counts=counts, all_count=sum(counts.values()), n=n, total=total)


@app.route('/admin/orders/<int:id>')
def admin_order(id):
    return render_template('admin/order_detail.html', o=db.get_or_404(Order, id))


@app.post('/admin/orders/<int:id>/status')
def admin_order_status(id):
    o = db.get_or_404(Order, id)
    new = request.form.get('status')
    if new not in FLOW[o.status]:
        flash('Chuyển trạng thái không hợp lệ.', 'danger')
    else:
        if new == 'Đã huỷ':
            for i in o.items:
                i.book.stock += i.qty  # hoàn tồn kho
        o.status = new
        o.logs.append(OrderLog(status=new, note='Huỷ đơn, hoàn tồn kho' if new == 'Đã huỷ' else 'Cập nhật trạng thái'))
        db.session.commit()
        flash(f'Đơn #{o.id} chuyển sang "{new}".', 'success')
    return redirect(url_for('admin_order', id=id))


# ------------------------------------------------------------ Dữ liệu mẫu
@app.cli.command('seed')
def seed():
    """flask --app app seed : tạo danh mục và sách mẫu."""
    if Category.query.first():
        return print('Đã có dữ liệu.')
    cats = {n: Category(name=n) for n in ['Lập trình', 'Cơ sở dữ liệu', 'Công cụ', 'Mạng', 'Kỹ năng lập trình', 'Thiết kế']}
    data = [('Lập trình Python cơ bản', 'Nguyễn Văn A', 'Lập trình', 95000, 30, 2024),
            ('Giáo trình Flask', 'Miguel Grinberg', 'Lập trình', 120000, 20, 2018),
            ('Cơ sở dữ liệu', 'Trần Văn B', 'Cơ sở dữ liệu', 85000, 0, 2020),
            ('Pro Git', 'Scott Chacon', 'Công cụ', 150000, 15, 2014),
            ('Mạng máy tính', 'Lê Văn C', 'Mạng', 110000, 12, 2021),
            ('Clean Code', 'Robert C. Martin', 'Kỹ năng lập trình', 180000, 5, 2008)]
    db.session.add_all(cats.values())
    db.session.add_all(Book(title=t, author=a, category=cats[c], price=p, stock=s, year=y, publisher='NXB Đại học Huế',
                            description=f'Giới thiệu ngắn về "{t}".') for t, a, c, p, s, y in data)
    db.session.commit()
    print('Đã tạo dữ liệu mẫu.')


with app.app_context():
    os.makedirs(COVER_DIR, exist_ok=True)
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
