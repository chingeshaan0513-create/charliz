# Charliz — Локал AI туслах (Windows)

Python, Flask болон Gemini API дээр суурилсан хувийн локал AI туслах. Олон сессийн яриа, Windows-ийн локал автоматжуулалт болон арын горимд асах тохиргоотой.

## Гол боломжууд
- **Вэб интерфэйс ба API (`server.py`):** Хэрэглэгчийн интерфэйсийг ажиллуулж, чат болон сессийн хүсэлтүүдийг локал түвшинд боловсруулна.
- **Агент ба хамгаалалтын логик (`agent.py`, `guard_agent.py`):** Загварын хариу, санах ой/сессийн зохицуулалт болон аюулгүй байдлын шалгалтыг удирдана.
- **Протокол ба системийн холболт (`protocol_handler.py`, `register_charliz.reg`):** Windows дээр тусгай локал протокол бүртгэнэ.
- **Нэг товшилтоор асаах (`Open_Charliz.bat`, `launch_charliz.vbs`):** Серверийг арын горимд асааж, хөтчийг автоматаар нээнэ.

## Төслийн бүтэц
```text
charliz/
├── server.py
├── agent.py
├── guard_agent.py
├── protocol_handler.py
├── register_charliz.reg
├── launch_charliz.vbs
├── Open_Charliz.bat
├── index.html
├── .env.example
└── .gitignore
