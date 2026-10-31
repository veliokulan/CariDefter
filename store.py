from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterator


def money_to_cents(value: Any) -> int:
    if value in (None, ""):
        return 0
    return int((Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _legacy_text(value: bytes) -> str:
    return value.decode("cp1254", errors="replace")


class Store:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.db_path, timeout=10)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 10000")
        try:
            yield con
        finally:
            con.close()

    def initialize(self) -> None:
        with self.connect() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    period TEXT NOT NULL DEFAULT '',
                    phone TEXT DEFAULT '',
                    fax TEXT DEFAULT '',
                    address TEXT DEFAULT '',
                    province TEXT DEFAULT '',
                    district TEXT DEFAULT '',
                    tax_office TEXT DEFAULT '',
                    tax_number TEXT DEFAULT '',
                    currency TEXT NOT NULL DEFAULT 'TL',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
                    legacy_id INTEGER UNIQUE,
                    created_date TEXT DEFAULT '',
                    code TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL,
                    contact TEXT DEFAULT '',
                    mobile TEXT DEFAULT '',
                    phone TEXT DEFAULT '',
                    fax TEXT DEFAULT '',
                    address TEXT DEFAULT '',
                    province TEXT DEFAULT '',
                    district TEXT DEFAULT '',
                    tax_office TEXT DEFAULT '',
                    tax_number TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    website TEXT DEFAULT '',
                    credit_limit_cents INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Aktif',
                    notes TEXT DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
                    legacy_id INTEGER UNIQUE,
                    movement_date TEXT NOT NULL,
                    movement_time TEXT NOT NULL DEFAULT '',
                    kind TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    debit_cents INTEGER NOT NULL DEFAULT 0,
                    credit_cents INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    CHECK (debit_cents >= 0 AND credit_cents >= 0),
                    CHECK (debit_cents = 0 OR credit_cents = 0)
                );
                CREATE TABLE IF NOT EXISTS descriptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS import_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    source TEXT NOT NULL,
                    customers INTEGER NOT NULL DEFAULT 0,
                    movements INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_customers_name ON customers(name COLLATE NOCASE);
                CREATE INDEX IF NOT EXISTS idx_customers_code ON customers(code);
                CREATE INDEX IF NOT EXISTS idx_movements_customer_date
                    ON movements(customer_id, movement_date, movement_time);
                CREATE INDEX IF NOT EXISTS idx_movements_date ON movements(movement_date);
                """
            )
            existing = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
            if not existing:
                con.execute("INSERT INTO companies(name,period) VALUES(?,?)", ("Yeni Firma", str(datetime.now().year)))
            con.commit()
        self._import_legacy_once()

    def _import_legacy_once(self) -> None:
        with self.connect() as con:
            if con.execute("SELECT 1 FROM import_log LIMIT 1").fetchone():
                return
        old_dir = Path(r"C:\TERKON\Veresiye\Data")
        company_file, accounts_file = old_dir / "Data.edb", old_dir / "Frm1.edb"
        if not company_file.exists() or not accounts_file.exists():
            return
        legacy_company = sqlite3.connect(f"file:{company_file.as_posix()}?mode=ro", uri=True)
        legacy_company.row_factory = sqlite3.Row
        legacy_company.text_factory = _legacy_text
        legacy_accounts = sqlite3.connect(f"file:{accounts_file.as_posix()}?mode=ro", uri=True)
        legacy_accounts.row_factory = sqlite3.Row
        legacy_accounts.text_factory = _legacy_text
        try:
            firm = legacy_company.execute("SELECT * FROM Firma ORDER BY ID LIMIT 1").fetchone()
            setting = legacy_company.execute("SELECT * FROM Setting LIMIT 1").fetchone()
            old_customers = legacy_accounts.execute("SELECT * FROM CariKart ORDER BY ID").fetchall()
            old_movements = legacy_accounts.execute("SELECT * FROM Data ORDER BY ID").fetchall()
            old_descriptions = legacy_accounts.execute("SELECT DISTINCT Aciklama FROM ATemp ORDER BY Aciklama").fetchall()
        finally:
            legacy_company.close()
            legacy_accounts.close()

        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            if firm:
                con.execute(
                    """UPDATE companies SET name=?,period=?,phone=?,fax=?,address=?,province=?,
                       district=?,tax_office=?,tax_number=?,currency=? WHERE id=1""",
                    (firm["Unvan"] or "Yeni Firma", str(firm["Donem"] or ""), firm["Tel"] or "",
                     firm["Fax"] or "", firm["Adres"] or "", firm["il"] or "", firm["ilce"] or "",
                     firm["VergiDaire"] or "", firm["VergiNo"] or "", firm["PBirim"] or "TL"),
                )
            for c in old_customers:
                con.execute(
                    """INSERT OR IGNORE INTO customers(
                       id,company_id,legacy_id,created_date,code,name,contact,mobile,phone,fax,address,
                       province,district,tax_office,tax_number,email,website,credit_limit_cents,status,
                       notes,updated_at)
                       VALUES(?,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
                    (c["ID"], c["ID"], c["Tarih"] or "", c["Kod"] or "", c["Unvan"] or "(İsimsiz cari)",
                     c["Yetkili"] or "", c["Gsm"] or "", c["Tel"] or "", c["Fax"] or "", c["Adres"] or "",
                     c["il"] or "", c["ilce"] or "", c["VergiDaire"] or "", c["VergiNo"] or "",
                     c["EPosta"] or "", c["Web"] or "", money_to_cents(c["CLimit"]),
                     c["Hesap"] or "Aktif", c["CNot"] or ""),
                )
            for m in old_movements:
                debit = money_to_cents(m["Borc"])
                credit = money_to_cents(m["Alacak"])
                con.execute(
                    """INSERT OR IGNORE INTO movements(
                       id,customer_id,legacy_id,movement_date,movement_time,kind,description,
                       debit_cents,credit_cents)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    (m["ID"], m["CariKartID"], m["ID"], m["Tarih"] or "2020-01-01",
                     m["Saat"] or "", m["Tur"] or "Hareket", m["Aciklama"] or "", debit, credit),
                )
            for row in old_descriptions:
                description = row["Aciklama"]
                if description:
                    con.execute("INSERT OR IGNORE INTO descriptions(description) VALUES(?)", (description,))
            if setting:
                # Keep only non-secret display and filtering preferences. The legacy password,
                # SMTP password, user identity and backup path are deliberately not imported.
                values = {
                    "legacy_query_mode": setting["VSorgu"],
                    "legacy_search_mode": setting["VAra"],
                    "legacy_account_filter": setting["VHesap"],
                    "legacy_status_filter": setting["VFiltre"],
                    "legacy_theme": setting["Tema"],
                    "legacy_animation": setting["Animasyon"],
                    "legacy_autocomplete": setting["TempSave"],
                    "legacy_default_smtp_host": setting["E_Smtp"],
                    "legacy_default_smtp_port": setting["E_Port"],
                }
                con.executemany(
                    "INSERT OR REPLACE INTO preferences(key,value) VALUES(?,?)",
                    [(k, "" if v is None else str(v)) for k, v in values.items()],
                )
            con.execute(
                "INSERT INTO import_log(source,customers,movements) VALUES(?,?,?)",
                (str(accounts_file), len(old_customers), len(old_movements)),
            )
            con.commit()

    def company(self) -> dict[str, Any]:
        with self.connect() as con:
            return dict(con.execute("SELECT * FROM companies ORDER BY id LIMIT 1").fetchone())

    def save_company(self, values: dict[str, Any]) -> None:
        with self.connect() as con:
            con.execute(
                """UPDATE companies SET name=?,period=?,phone=?,fax=?,address=?,province=?,
                   district=?,tax_office=?,tax_number=?,currency=? WHERE id=1""",
                tuple(values.get(k, "") for k in
                      ("name","period","phone","fax","address","province","district","tax_office","tax_number"))
                + (values.get("currency", "TL"),),
            )
            con.commit()

    def customers(self, search: str = "", status: str = "Aktif", company_id: int = 1) -> list[dict[str, Any]]:
        clauses = ["c.company_id=?"]
        args: list[Any] = [company_id]
        if status != "Tümü":
            clauses.append("c.status=?")
            args.append(status)
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(c.code LIKE ? OR c.name LIKE ? OR c.contact LIKE ? OR c.phone LIKE ? OR c.mobile LIKE ?)")
            args.extend([like] * 5)
        where = " AND ".join(clauses)
        with self.connect() as con:
            return [dict(r) for r in con.execute(
                f"""SELECT c.*,
                    COALESCE(SUM(m.debit_cents),0) AS debit_total,
                    COALESCE(SUM(m.credit_cents),0) AS credit_total,
                    COALESCE(SUM(m.debit_cents-m.credit_cents),0) AS balance_cents,
                    MAX(m.movement_date) AS last_activity
                    FROM customers c LEFT JOIN movements m ON m.customer_id=c.id
                    WHERE {where} GROUP BY c.id ORDER BY c.name COLLATE NOCASE,c.id""", args
            )]

    def customer(self, customer_id: int) -> dict[str, Any] | None:
        with self.connect() as con:
            row = con.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
            return dict(row) if row else None

    def next_code(self) -> str:
        with self.connect() as con:
            codes = [r[0] for r in con.execute("SELECT code FROM customers")]
        nums = [int(c) for c in codes if c and c.isdigit()]
        return str(max(nums, default=0) + 1).zfill(max([len(c) for c in codes if c and c.isdigit()] or [5]))

    def save_customer(self, values: dict[str, Any], customer_id: int | None = None) -> int:
        fields = ("created_date","code","name","contact","mobile","phone","fax","address","province",
                  "district","tax_office","tax_number","email","website","credit_limit_cents","status","notes")
        payload = [values.get(k, "") for k in fields]
        with self.connect() as con:
            if customer_id is None:
                cur = con.execute(
                    f"INSERT INTO customers(company_id,{','.join(fields)}) VALUES(1,{','.join('?' for _ in fields)})",
                    payload,
                )
                customer_id = int(cur.lastrowid)
            else:
                con.execute(
                    f"UPDATE customers SET {','.join(f'{k}=?' for k in fields)},updated_at=CURRENT_TIMESTAMP WHERE id=?",
                    (*payload, customer_id),
                )
            con.commit()
            return customer_id

    def delete_customer(self, customer_id: int) -> None:
        with self.connect() as con:
            count = con.execute("SELECT COUNT(*) FROM movements WHERE customer_id=?", (customer_id,)).fetchone()[0]
            if count:
                raise ValueError("Bu cariye bağlı hareketler var. Kart silinemez; durumu Kapalı olarak değiştirin.")
            con.execute("DELETE FROM customers WHERE id=?", (customer_id,))
            con.commit()

    def movements(self, customer_id: int | None = None, date_from: str = "", date_to: str = "",
                  kind: str = "Tümü", search: str = "") -> list[dict[str, Any]]:
        clauses: list[str] = []
        args: list[Any] = []
        if customer_id:
            clauses.append("m.customer_id=?")
            args.append(customer_id)
        if date_from:
            clauses.append("m.movement_date>=?")
            args.append(date_from)
        if date_to:
            clauses.append("m.movement_date<=?")
            args.append(date_to)
        if kind != "Tümü":
            clauses.append("m.kind=?")
            args.append(kind)
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(m.description LIKE ? OR m.kind LIKE ? OR c.name LIKE ? OR c.code LIKE ?)")
            args.extend([like] * 4)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self.connect() as con:
            return [dict(r) for r in con.execute(
                """SELECT m.*,c.code,c.name AS customer_name
                   FROM movements m JOIN customers c ON c.id=m.customer_id"""
                + where + " ORDER BY m.movement_date DESC,m.movement_time DESC,m.id DESC", args
            )]

    def movement(self, movement_id: int) -> dict[str, Any] | None:
        with self.connect() as con:
            row = con.execute("SELECT * FROM movements WHERE id=?", (movement_id,)).fetchone()
            return dict(row) if row else None

    def save_movement(self, values: dict[str, Any], movement_id: int | None = None) -> int:
        debit, credit = int(values.get("debit_cents", 0)), int(values.get("credit_cents", 0))
        if debit < 0 or credit < 0 or (debit and credit) or (not debit and not credit):
            raise ValueError("Tutar sıfırdan büyük olmalı; bir işlem hem iş hem tahsilat olamaz.")
        fields = ("customer_id","movement_date","movement_time","kind","description","debit_cents","credit_cents")
        payload = tuple(values.get(k, "") for k in fields)
        with self.connect() as con:
            if movement_id is None:
                cur = con.execute(
                    f"INSERT INTO movements({','.join(fields)}) VALUES({','.join('?' for _ in fields)})",
                    payload,
                )
                movement_id = int(cur.lastrowid)
            else:
                con.execute(
                    f"UPDATE movements SET {','.join(f'{k}=?' for k in fields)} WHERE id=?",
                    (*payload, movement_id),
                )
            desc = str(values.get("description", "")).strip()
            if desc:
                con.execute("INSERT OR IGNORE INTO descriptions(description) VALUES(?)", (desc,))
            con.commit()
            return movement_id

    def delete_movement(self, movement_id: int) -> None:
        with self.connect() as con:
            con.execute("DELETE FROM movements WHERE id=?", (movement_id,))
            con.commit()

    def totals(self, customer_id: int | None = None, date_from: str = "", date_to: str = "") -> dict[str, int]:
        clauses, args = [], []
        if customer_id:
            clauses.append("customer_id=?")
            args.append(customer_id)
        if date_from:
            clauses.append("movement_date>=?")
            args.append(date_from)
        if date_to:
            clauses.append("movement_date<=?")
            args.append(date_to)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self.connect() as con:
            row = con.execute(
                f"SELECT COALESCE(SUM(debit_cents),0) debit,COALESCE(SUM(credit_cents),0) credit FROM movements{where}",
                args,
            ).fetchone()
            debit, credit = int(row["debit"]), int(row["credit"])
            return {"debit_cents": debit, "credit_cents": credit, "balance_cents": debit-credit}

    def monthly_summary(self, year: int) -> list[dict[str, Any]]:
        with self.connect() as con:
            return [dict(r) for r in con.execute(
                """SELECT substr(movement_date,1,7) AS month,
                   COALESCE(SUM(debit_cents),0) AS debit_cents,
                   COALESCE(SUM(credit_cents),0) AS credit_cents,
                   COUNT(*) AS count
                   FROM movements WHERE substr(movement_date,1,4)=?
                   GROUP BY substr(movement_date,1,7) ORDER BY month""", (str(year),)
            )]

    def descriptions(self) -> list[str]:
        with self.connect() as con:
            return [r[0] for r in con.execute("SELECT description FROM descriptions ORDER BY description COLLATE NOCASE")]

    def preference(self, key: str, default: str = "") -> str:
        with self.connect() as con:
            row = con.execute("SELECT value FROM preferences WHERE key=?", (key,)).fetchone()
            return str(row[0]) if row else default

    def set_preference(self, key: str, value: str) -> None:
        with self.connect() as con:
            con.execute("INSERT OR REPLACE INTO preferences(key,value) VALUES(?,?)", (key, value))
            con.commit()

    def dashboard(self) -> dict[str, Any]:
        with self.connect() as con:
            customers = con.execute("SELECT COUNT(*) FROM customers WHERE status='Aktif'").fetchone()[0]
            row = con.execute(
                "SELECT COALESCE(SUM(debit_cents),0) debit,COALESCE(SUM(credit_cents),0) credit,COUNT(*) movements FROM movements"
            ).fetchone()
            recent = [dict(r) for r in con.execute(
                """SELECT m.*,c.code,c.name AS customer_name FROM movements m
                   JOIN customers c ON c.id=m.customer_id
                   ORDER BY m.movement_date DESC,m.movement_time DESC,m.id DESC LIMIT 8"""
            )]
            return {"customers": customers, "debit_cents": row["debit"], "credit_cents": row["credit"],
                    "balance_cents": row["debit"]-row["credit"], "movement_count": row["movements"],
                    "recent": recent}

    def backup(self, destination: Path) -> Path:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as source:
            target = sqlite3.connect(destination)
            try:
                source.backup(target)
            finally:
                target.close()
        return destination

    def restore(self, source_path: Path) -> None:
        source_path = Path(source_path)
        with sqlite3.connect(source_path) as src:
            check = src.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise ValueError("Seçilen yedek sağlam bir CariDefter veritabanı değil.")
        with self.connect() as target, sqlite3.connect(source_path) as source:
            source.backup(target)
        self.initialize()

