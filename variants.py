"""24 рівнозначні варіанти: серверний доступ за ролями viewer/editor.

Таблиця має збігатися з таблицею варіантів у методичних указаннях.
"""

_RESOURCES = [
    "Звіти", "Інциденти", "Події аудиту", "Облікові записи",
    "Правила моніторингу", "Профіль загроз", "Список пристроїв", "Політики безпеки",
    "База активів", "Оповіщення", "Результати сканування", "Ключові показники",
]
VARIANTS = {}
for _index, _resource in enumerate(_RESOURCES):
    _odd = 2 * _index + 1
    VARIANTS[_odd] = {"resource": _resource, "method": "GET", "roles": ["viewer", "editor"]}
    VARIANTS[_odd + 1] = {"resource": _resource, "method": "POST", "roles": ["editor"]}

# Виняток за методичними вказівками: перегляд облікових записів — лише для editor.
VARIANTS[7]["roles"] = ["editor"]
