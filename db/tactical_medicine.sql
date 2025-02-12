-- Таблица Пользователь
CREATE TABLE Пользователь (
    Позывной TEXT PRIMARY KEY,
    Фамилия TEXT NOT NULL,
    Имя TEXT NOT NULL,
    Отчество TEXT,
    Роль TEXT CHECK (Роль IN ('Курсант', 'Инструктор', 'Администратор')) NOT NULL,
    Биография TEXT,
    Номер_телефона TEXT UNIQUE NOT NULL,
    Пароль TEXT NOT NULL,
    Почта TEXT UNIQUE NOT NULL
);

-- Таблица Курсант
CREATE TABLE Курсант (
    Позывной TEXT PRIMARY KEY REFERENCES Пользователь(Позывной) ON DELETE CASCADE,
    Уровень_подготовки TEXT NOT NULL CHECK (Уровень_подготовки IN ('Рядовой', 'Сержант', 'Прапорщик'))
);

-- Таблица Инструктор
CREATE TABLE Инструктор (
    Позывной TEXT PRIMARY KEY REFERENCES Пользователь(Позывной) ON DELETE CASCADE,
    Специализация TEXT NOT null
    Звание TEXT NOT NULL CHECK (Звание IN ('Лейтенант', 'Капитан', 'Майор', 'Полковник'))
);

-- Таблица Курс
CREATE TABLE Курс (
    Название TEXT PRIMARY KEY,
    Описание TEXT NOT NULL,
    Дата_начала DATE NOT NULL,
    Дата_окончания DATE NOT NULL CHECK (Дата_окончания > Дата_начала),
    Дата_добавления_теста DATE,
    Позывной_инструктора TEXT REFERENCES Инструктор(Позывной) ON DELETE SET NULL
);

-- Таблица Курс курсанта 
CREATE TABLE Курс_курсанта (
    Позывной_курсанта TEXT REFERENCES Курсант(Позывной) ON DELETE CASCADE,
    Название_курса TEXT REFERENCES Курс(Название) ON DELETE CASCADE,
    PRIMARY KEY (Позывной_курсанта, Название_курса)
);

-- Таблица Материал
CREATE TABLE Материал (
    Название TEXT PRIMARY KEY,
    Содержание TEXT NOT NULL,
    Дата_добавления TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    Дата_обновления TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    Название_курса TEXT REFERENCES Курс(Название) ON DELETE CASCADE
);

-- Таблица Материал курса 
CREATE TABLE Материал_курса (
    Название_курса TEXT REFERENCES Курс(Название) ON DELETE CASCADE,
    Название_материала TEXT REFERENCES Материал(Название) ON DELETE CASCADE,
    PRIMARY KEY (Название_курса, Название_материала)
);

