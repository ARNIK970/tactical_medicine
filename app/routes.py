import psycopg2
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_database_connection
from app import app

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'

@app.route('/')
def home():
    if 'username' in session:
        username = session['username']
        return render_template('index.html', username=username)
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        last_name = request.form['last_name']
        first_name = request.form['first_name']
        middle_name = request.form['middle_name']
        bio = request.form['bio']
        role = request.form['role']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']

        conn = get_database_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM Пользователь WHERE Позывной = %s OR Почта = %s", (username, email))
            if cursor.fetchone():
                return "Ошибка: Пользователь с таким позывным или email уже существует."

            cursor.execute("""
                INSERT INTO Пользователь (Позывной, Фамилия, Имя, Отчество, Роль, Номер_телефона, Почта, Пароль, Биография)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (username, last_name, first_name, middle_name, role, phone, email, password, bio))

            if role == 'Курсант':
                cursor.execute("""
                    INSERT INTO Курсант (Позывной, Уровень_подготовки)
                    VALUES (%s, %s)
                """, (username, 'Рядовой'))

            elif role == 'Инструктор':
                cursor.execute("""
                    INSERT INTO Инструктор (Позывной, Специализация, Звание)
                    VALUES (%s, %s, %s)
                """, (username, 'Тактик', 'Лейтенант'))

            conn.commit()

            return redirect(url_for('login'))

        except psycopg2.Error as e:
            print("Ошибка:", e)
            conn.rollback()
            return "Ошибка при регистрации"
        finally:
            cursor.close()
            conn.close()

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_database_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Пользователь WHERE Позывной = %s", (username,))
        user = cursor.fetchone()

        if user and user[7] == password:
            session['username'] = user[0]
            session['role'] = user[4]
            session['first_name'] = user[2]
            session['last_name'] = user[1]
            session['middle_name'] = user[3]
            session['bio'] = user[5]
            session['email'] = user[8]
            session['phone_number'] = user[6]
            return redirect(url_for('profile'))

        return "Неверный логин или пароль"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('home'))

@app.route('/update_preparation_level', methods=['POST'])
def update_preparation_level():
    if 'username' not in session:
        flash("Ошибка: Вы не авторизованы!", "danger")
        return redirect(url_for('login'))

    username = session['username']
    role = session.get('role')

    conn = get_database_connection()
    cursor = conn.cursor()

    try:
        if role == 'Курсант':
            new_level = request.form.get('preparation_level')

            if new_level in ['Рядовой', 'Сержант', 'Прапорщик']:
                cursor.execute("""
                    UPDATE Курсант SET Уровень_подготовки = %s WHERE Позывной = %s
                """, (new_level, username))
                session['preparation_level'] = new_level
                flash("Уровень подготовки обновлен!", "success")
            else:
                flash("Ошибка: Недопустимый уровень подготовки!", "danger")

        elif role == 'Инструктор':
            new_specialization = request.form.get('specialization')
            new_rank = request.form.get('rank')

            if new_specialization:
                cursor.execute("""
                    UPDATE Инструктор SET Специализация = %s WHERE Позывной = %s
                """, (new_specialization, username))
                session['specialization'] = new_specialization
                flash("Специализация обновлена!", "success")

            if new_rank in ['Лейтенант', 'Капитан', 'Майор', 'Полковник']:
                cursor.execute("""
                    UPDATE Инструктор SET Звание = %s WHERE Позывной = %s
                """, (new_rank, username))
                session['rank'] = new_rank
                flash("Звание обновлено!", "success")
            else:
                flash("Ошибка: Недопустимое звание!", "danger")

        conn.commit()

    except psycopg2.Error as e:
        conn.rollback()
        flash(f"Ошибка базы данных: {e.pgerror}", "danger")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('profile'))


@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session.get('username')
    role = session.get('role', 'Пользователь')

    preparation_level = 'Не указано'
    specialization = 'Не указана'
    rank = 'Не указано'
    user_courses = []

    conn = get_database_connection()

    try:
        with conn.cursor() as cursor:
            if role == 'Курсант':
                cursor.execute("SELECT Уровень_подготовки FROM Курсант WHERE Позывной = %s", (username,))
                result = cursor.fetchone()
                if result:
                    preparation_level = result[0]

                cursor.execute("""
                    SELECT Курс.Название, Курс.Описание, Курс.Дата_начала, Курс.Дата_окончания
                    FROM Курс
                    JOIN Курс_курсанта ON Курс.Название = Курс_курсанта.Название_курса
                    WHERE Курс_курсанта.Позывной_курсанта = %s
                """, (session["username"],))
                user_courses = cursor.fetchall()

            elif role == 'Инструктор':
                cursor.execute("SELECT Специализация, Звание FROM Инструктор WHERE Позывной = %s", (username,))
                result = cursor.fetchone()
                if result:
                    specialization, rank = result

                cursor.execute("SELECT Название FROM Курс WHERE Позывной_инструктора = %s", (username,))
                user_courses = cursor.fetchall()

    finally:
        conn.close()

    return render_template('profile.html',
                           username=username,
                           first_name=session.get('first_name', 'Не указано'),
                           last_name=session.get('last_name', 'Не указано'),
                           middle_name=session.get('middle_name', 'Не указано'),
                           bio=session.get('bio', 'Отсутствует'),
                           role=role,
                           email=session.get('email', 'Не указано'),
                           phone_number=session.get('phone_number', 'Не указано'),
                           preparation_level=preparation_level,
                           specialization=specialization,
                           rank=rank,
                           user_courses=[course[0] for course in user_courses])

@app.route("/materials")
def materials_list():
    conn = get_database_connection()
    cur = conn.cursor()

    cur.execute("SELECT Название FROM Материал")
    materials = [{"Название": row[0]} for row in cur.fetchall()]

    cur.close()
    conn.close()

    return render_template("materials.html", materials=materials)

@app.route("/add_material", methods=["GET", "POST"])
def add_material():
    conn = get_database_connection()
    with conn.cursor() as cur:
        # Получаем список доступных курсов
        cur.execute("SELECT Название FROM Курс")
        courses = [row[0] for row in cur.fetchall()]
    conn.close()

    if request.method == "POST":
        title = request.form.get("title")
        course_name = request.form.get("course_name")
        content = request.form.get("content")

        if not title or not course_name or not content:
            flash("Все поля обязательны для заполнения!", "danger")
            return redirect(url_for("add_material"))

        conn = get_database_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM Курс WHERE Название = %s", (course_name,))
                if cur.fetchone() is None:
                    flash("Выбранный курс не найден в базе данных!", "danger")
                    return redirect(url_for("add_material"))

                cur.execute("""
                    INSERT INTO Материал (Название, Содержание, Дата_добавления, Дата_обновления, Название_курса)
                    VALUES (%s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, %s)
                    ON CONFLICT (Название) DO NOTHING;
                """, (title, content, course_name))

                cur.execute("""
                    INSERT INTO Материал_курса (Название_курса, Название_материала)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING;
                """, (course_name, title))

                flash("Материал успешно добавлен и привязан к курсу!", "success")
            conn.commit()
        except Exception as e:
            conn.rollback()
            flash(f"Ошибка при добавлении материала: {e}", "danger")
        finally:
            conn.close()

        return redirect(url_for("materials_list"))

    return render_template("add_material.html", courses=courses)

@app.route('/delete_material', methods=['POST'])
def delete_material():
    material_name = request.form.get("material_name")
    if not material_name:
        flash("Ошибка: название материала не указано.", "error")
        return redirect(url_for('materials'))

    conn = get_database_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM "Материал_курса" WHERE "Название_материала" = %s', (material_name,))
            cur.execute('DELETE FROM "Материал" WHERE "Название" = %s', (material_name,))
        conn.commit()
        flash("Материал успешно удалён", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Ошибка при удалении: {e}", "error")
    finally:
        conn.close()

    return redirect(url_for('materials_list'))

@app.route('/course/<string:course_name>')
def course_details(course_name):
    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Название, Описание, Дата_начала, Дата_окончания, Позывной_инструктора
        FROM Курс
        WHERE Название = %s;
    """, (course_name,))
    course = cursor.fetchone()

    if course is None:
        cursor.close()
        conn.close()
        return "Курс не найден", 404

    course_dict = {
        "Название": course[0],
        "Описание": course[1],
        "Дата_начала": course[2],
        "Дата_окончания": course[3],
        "Позывной_инструктора": course[4] or "Не указан"
    }

    cursor.execute("""
        SELECT Материал.Название, Материал.Содержание, Материал.Дата_добавления
        FROM Материал
        INNER JOIN Материал_курса ON Материал.Название = Материал_курса.Название_материала
        WHERE Материал_курса.Название_курса = %s
        ORDER BY Материал.Дата_добавления DESC;
    """, (course_name,))

    materials = cursor.fetchall() or []
    materials_list = [
        {
            "Название": m[0],
            "Содержание": m[1] if m[1] else "Нет данных",
            "Дата_добавления": m[2] if m[2] else "Неизвестно"
        }
        for m in materials
    ]

    cursor.execute("""
        SELECT К.Позывной_курсанта, У.Уровень_подготовки
        FROM Курс_курсанта К
        JOIN Курсант У ON К.Позывной_курсанта = У.Позывной
        WHERE К.Название_курса = %s;
    """, (course_name,))

    students = cursor.fetchall() or []
    students_list = [
        {"Позывной": s[0], "Уровень_подготовки": s[1] if s[1] else "Не указан"}
        for s in students
    ]

    cursor.close()
    conn.close()

    return render_template(
        'course_details.html',
        course=course_dict,
        materials=materials_list,
        students=students_list
    )

@app.route("/courses")
def courses():
    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT Название, Описание, Дата_начала, Дата_окончания, Дата_добавления_теста, Позывной_инструктора FROM Курс")
    courses = cursor.fetchall()

    conn.close()

    courses = [
        {
            "Название": course[0],
            "Описание": course[1],
            "Дата_начала": course[2],
            "Дата_окончания": course[3],
            "Дата_добавления_теста": course[4],
            "Позывной_инструктора": course[5],
        }
        for course in courses
    ]

    return render_template('courses.html', courses=courses)

@app.route('/add_course', methods=['POST'])
def add_course():
    if 'role' not in session or session['role'] != "Инструктор":
        return redirect(url_for('login'))

    title = request.form['title']
    description = request.form['description']
    start_date = request.form['start_date']
    end_date = request.form['end_date']
    test_date = request.form['test_date'] if request.form['test_date'] else None
    instructor_callsign = request.form['instructor_callsign']

    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO Курс (Название, Описание, Дата_начала, Дата_окончания, Дата_добавления_теста, Позывной_инструктора)
        VALUES (%s, %s, %s, %s, %s, %s)
    ''', (title, description, start_date, end_date, test_date, instructor_callsign))

    conn.commit()
    conn.close()

    flash("Курс успешно добавлен!", "success")
    return redirect(url_for('courses'))

@app.route('/enroll_course', methods=['POST'])
def enroll_course():
    if 'username' not in session or session.get('role') != 'Курсант':
        flash("Вы должны быть авторизованы как курсант для записи на курс.", "danger")
        return redirect(url_for('courses'))

    позывной_курсанта = session['username']
    название_курса = request.form.get('course_name')

    if not название_курса:
        flash("Ошибка: курс не найден.", "danger")
        return redirect(url_for('courses'))

    conn = get_database_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT 1 FROM "Курс_курсанта"
            WHERE "Позывной_курсанта" = %s AND "Название_курса" = %s
        """, (позывной_курсанта, название_курса))

        if cursor.fetchone():
            flash("Вы уже записаны на этот курс.", "warning")
        else:
            cursor.execute("""
                INSERT INTO "Курс_курсанта" ("Позывной_курсанта", "Название_курса")
                VALUES (%s, %s)
            """, (позывной_курсанта, название_курса))
            conn.commit()
            flash("Вы успешно записались на курс!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Ошибка при записи на курс: {str(e)}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('courses'))

@app.route('/course/<string:course_name>')
def course_detail_by_name(course_name):
    if 'role' not in session or session['role'] != 'Инструктор':
        return redirect(url_for('courses'))

    conn = get_database_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Курс WHERE Название = %s", (course_name,))
    course = cursor.fetchone()

    if not course:
        return "Курс не найден", 404

    if request.method == 'POST':
        description = request.form['description']
        start_date = request.form['start_date']
        end_date = request.form['end_date']

        cursor.execute("""
            UPDATE Курс SET Описание = %s, Дата_начала = %s, Дата_окончания = %s 
            WHERE Название = %s
        """, (description, start_date, end_date, course_name))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('courses'))

    cursor.close()
    conn.close()
    return render_template('edit_course.html', course=course)

@app.route('/delete_course', methods=['POST'])
def delete_course():
    if 'role' not in session or session['role'] != "Инструктор":
        flash("Доступ запрещен!", "danger")
        return redirect(url_for('courses'))

    course_name = request.form['course_name']

    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM Курс WHERE Название = %s", (course_name,))
    conn.commit()
    conn.close()

    flash(f'Курс "{course_name}" успешно удален!', "success")
    return redirect(url_for('courses'))

if __name__ == '__main__':
    app.run(debug=True)