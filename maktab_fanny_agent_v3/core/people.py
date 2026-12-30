"""Local directory and membership-filtered conversations, separate from agent inboxes."""

import hashlib
import secrets
import time
from .workspace_bridge import database
from ai.guard import clean

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS people(id TEXT PRIMARY KEY,identity TEXT UNIQUE,name TEXT,bio TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY,title TEXT)",
    "CREATE TABLE IF NOT EXISTS participants(room TEXT,person TEXT,PRIMARY KEY(room,person))",
    "CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,room TEXT,sender TEXT,body TEXT,created INTEGER)",
    "CREATE INDEX IF NOT EXISTS notes_room ON notes(room,id)",
)


def dispatch(user, data):
    if not user:
        raise ValueError("سجّل الدخول لفتح دليل مساحة العمل")
    identity = hashlib.sha256(
        (user.get("device", "") + ":" + user["email"].lower()).encode()
    ).hexdigest()

    def field(key, limit=80, optional=False):
        val = data.get(key, "")
        if (
            not isinstance(val, str)
            or len(val) > limit
            or (key != "room" and clean(val) != val)
            or (not optional and not val.strip())
        ):
            raise ValueError("تحقق من الحقول ولا ترسل أسرارًا")
        return val.strip()

    with database() as db:
        for stmt in SCHEMA:
            db.execute(stmt)
        db.execute(
            "INSERT INTO people(id,identity,name) VALUES(?,?,?) ON CONFLICT(identity) DO NOTHING",
            (
                str(secrets.randbelow(900000000) + 100000000),
                identity,
                user["name"][:80],
            ),
        )

        def profile():
            return dict(
                db.execute(
                    "SELECT id,name,bio FROM people WHERE identity=?", (identity,)
                ).fetchone()
            )

        me = profile()["id"]
        action = data.get("action", "list")
        room = field("room", 60, True)
        if action == "edit":
            db.execute(
                "UPDATE people SET name=?,bio=? WHERE id=?",
                (field("name"), field("bio", 200, True), me),
            )
        elif action in ("add", "group"):
            members = {me}
            for key in field("members", 500).split(","):
                rows = db.execute(
                    "SELECT id FROM people WHERE id=? OR name=?",
                    (key.strip(), key.strip()),
                ).fetchall()
                if len(rows) != 1 or rows[0][0] == me:
                    raise ValueError("استخدم ERTH ID لصديق سجّل دخوله على هذا الخادم")
                members.add(rows[0][0])
            if action == "add" and len(members) != 2:
                raise ValueError("اختر صديقًا واحدًا")
            room = (
                "d" + "-".join(sorted(members))
                if action == "add"
                else "g" + secrets.token_hex(12)
            )
            db.execute(
                "INSERT OR IGNORE INTO rooms VALUES(?,?)",
                (room, field("title") if action == "group" else ""),
            )
            db.executemany(
                "INSERT OR IGNORE INTO participants VALUES(?,?)",
                [(room, i) for i in members],
            )
        elif action not in ("list", "send"):
            raise ValueError("إجراء غير صالح")
        if (
            room
            and not db.execute(
                "SELECT 1 FROM participants WHERE person=? AND room=?", (me, room)
            ).fetchone()
        ):
            raise ValueError("المحادثة غير متاحة")
        if action == "send":
            if not room:
                raise ValueError("اختر محادثة")
            db.execute(
                "INSERT INTO notes(room,sender,body,created) VALUES(?,?,?,?)",
                (room, me, field("text", 4000), int(time.time())),
            )
        rooms = [
            dict(r)
            for r in db.execute(
                """SELECT r.id,coalesce(nullif(r.title,''),p.name) name,p.id friend,
              (SELECT body FROM notes WHERE room=r.id ORDER BY id DESC LIMIT 1) preview,
              (SELECT created FROM notes WHERE room=r.id ORDER BY id DESC LIMIT 1) stamp
              FROM participants a JOIN rooms r ON r.id=a.room
              LEFT JOIN participants b ON b.room=r.id AND b.person!=a.person AND r.title=''
              LEFT JOIN people p ON p.id=b.person WHERE a.person=? ORDER BY stamp DESC""",
                (me,),
            )
        ]
        notes = [
            dict(r)
            for r in db.execute(
                """SELECT n.id,p.name,n.body,n.sender,n.created FROM notes n
            JOIN people p ON p.id=n.sender WHERE n.room=? ORDER BY n.id DESC LIMIT 200""",
                (room,),
            )
        ]
        return dict(me=profile(), rooms=rooms, room=room, notes=notes[::-1])
