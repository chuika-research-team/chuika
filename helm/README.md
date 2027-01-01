## Что нужно для запуска

`docker`, `minikube`, `helm`, `envsubst` и `task` ([go-task](https://taskfile.dev/installation/)).

## Как запустить

```bash
cp .env.example .env
# заполнить значения актуальными
task up
```

## Команды

- `task up` — поднять или обновить всё
- `task status` — посмотреть поды, PVC и сервисы
- `task pf:pg` — пробросить PostgreSQL на `localhost:5432`
- `task pf:vl` — пробросить VictoriaLogs на `localhost:9428`
- `task down` — удалить релизы (данные на дисках останутся)

Точечный перенакат: `task config`, `task postgres`, `task logging`.

Снести вообще всё вместе с данными: `kubectl delete namespace chuika logging`.

