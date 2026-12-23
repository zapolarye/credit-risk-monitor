# Credit Risk Monitor | Apache Superset

**End-to-end BI case study · Credit portfolio analytics · SQL · Python · SQLite · Apache Superset**

[Data model and metrics](docs/metrics.md) · [SQL models](sql/02_marts.sql) · [Quality checks](outputs/quality_checks.csv) · [Superset import bundle](outputs/credit_risk_dashboard_docker.zip)

> Самостоятельный портфолио-кейс на исторических открытых данных.

![Superset dashboard — portfolio overview and KPI](assets/superset-overview.png)

![Superset dashboard — migration matrix and credit risk segments](assets/superset-risk-details.png)

*Скриншоты реального дашборда Apache Superset, запущенного на macOS через Docker Desktop. Все 12 виджетов отображаются; значения KPI сверены с SQL-агрегатами.*

## 01 · Бизнес-задача

Риск-менеджеру нужен мониторинг качества портфеля кредитных карт: где концентрируются просрочки, как клиенты переходят между стадиями задолженности и какие группы формируют наибольшее число фактических дефолтов. Задача BI — дать руководителю проверяемые метрики и направления расследования, а не автоматически выдать или отказать в кредите.

| Клиенты | Дефолт следующего месяца | 1+ мес. просрочки (сен) | 2+ мес. просрочки (сен) | Положительный баланс выписок |
|---:|---:|---:|---:|---:|
| 30 000 | 22,12% (6 636) | 22,73% | 10,43% | NT$ 1,537 млрд |

Тайвань, апрель–сентябрь 2005. Наблюдаемый исход приходится на следующий месяц после сентября. Денежные показатели — NTD, а не рубли.

## 02 · Архитектура

```mermaid
flowchart LR
    A[Official UCI XLS] --> B[Python typed staging]
    B --> C[SQL unpivot]
    C --> D[repayment_fact: 180K client-months]
    D --> E[SQL LAG: 150K transitions]
    D --> F[September outcome]
    E --> G[Aggregate SQLite marts]
    F --> G
    D --> G
    G --> H[13 SQL controls]
    G --> I[Apache Superset]
    I --> J[12 charts + month filter]
```

- **SQL:** разворот шести месяцев в длинный факт, оконная функция LAG, когортные знаменатели roll rate, взвешенные доли и контроль гранулярности.
- **Python:** парсинг XLS, построение таблиц и экспорт, автоматические проверки.
- **SQLite:** отдельное хранилище из семи агрегатных таблиц без идентификаторов клиентов и демографических полей.
- **Apache Superset 5.0.0:** 12 визуализаций, отдельная конфигурация семи датасетов, нативный фильтр месяца для динамики и миграций, KPI и статические выводы.
- **Docker Compose:** локальный демонстрационный запуск, отдельная метабаза, аналитический файл монтируется read-only; не продакшен-развёртывание.

## 03 · Бизнес-выводы

| Наблюдение | Действие / дальнейшая проверка |
|---|---|
| Доля 1+ просрочки увеличилась с 10,26% в апреле до 22,73% в сентябре. При этом код «1 месяц» встречается крайне редко до сентября. | Проверить кодирование исходных статусов и стабильность правил учёта перед интерпретацией скачка. |
| В сентябре 3 130 клиентов имели просрочку ≥2 месяцев; 2 177 (69,55%) из них дефолтнули в следующем месяце. | Приоритизировать анализ задолженности и причин неуплаты в этой группе. |
| Дефолт у группы без положительного кода просрочки — 13,83%, у 2 месяцев — 69,14%, у 3+ — 71,92%. | Оценивать величину и объём риска одновременно, а не только высокий процент. |
| Лимит <50 тыс. NT$: 36,07% дефолтов (максимальная доля); 50–149 тыс. NT$: 2 767 дефолтов (максимальное количество). | Локализовать концентрацию риска и исследовать смешивающие факторы. |
| В матрице переходов для исходной стадии «1 месяц» всего 34 перехода. | Не делать уверенных выводов по малой группе. |

Результаты описательные: связь с просрочкой/лимитом не доказывает причинность. Наблюдаемая доля дефолтов не является оценкой PD, а положительный баланс выписки не является EAD; LGD, ожидаемые потери и NPL не доступны.

## 04 · Качество и проверка

- **13/13 SQL-проверок:** уникальность, полнота, допустимые статусы, 180K строк клиент-месяц, 150K переходов, сверка 6 636 дефолтов, контроль знаменателей roll rate.
- **Superset:** установлен Apache Superset 5.0.0, создана локальная метабаза, dashboard bundle импортирован; 12/12 запросов к собственному REST API ответили HTTP 200 с непустыми данными. [Результаты](outputs/superset_query_validation.json).
- **macOS:** запуск через Docker Desktop и визуальное отображение 12 виджетов подтверждены; значения KPI совпадают с проверенными SQL-агрегатами. Взаимодействие с фильтром месяца отдельно не тестировалось.

## 05 · Запуск на Mac

Нужен Docker Desktop с Docker Compose и Python 3. После клонирования репозитория:

```bash
git clone https://github.com/zapolarye/credit-risk-monitor.git
cd credit-risk-monitor
bash start.sh
```

Откройте [http://localhost:8089/superset/dashboard/credit-risk-monitor/](http://localhost:8089/superset/dashboard/credit-risk-monitor/) после инициализации. Скрипт покажет локальный пароль, сгенерированный в `.env`. Он не включён в репозиторий. Порт 8089 выбран, чтобы не мешать существующей установке Superset на 8088.

Если дашборд ещё не загрузился: `docker compose logs -f superset`. Остановить контейнер: `docker compose down` (метаданные сохраняются в volume).

Если уже установлен Superset 5.x, можно подключить отдельный агрегатный SQLite-файл из `outputs/`, создать bundle с актуальным абсолютным путём через `python build_superset_bundle.py --database-path /path/to/risk_warehouse.sqlite` и импортировать через Dashboards → Import. Поддержку SQLite включайте только для изолированного локального демо.

## 06 · Воспроизвести SQL и данные с нуля

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-data.txt
mkdir -p data/raw
curl -fL 'https://archive.ics.uci.edu/static/public/350/default%2Bof%2Bcredit%2Bcard%2Bclients.zip' -o data/raw/uci_credit_card.zip
python build_warehouse.py
python build_superset_bundle.py --database-path /app/risk/outputs/risk_warehouse.sqlite --output outputs/credit_risk_dashboard_docker.zip
```

Репозиторий уже включает агрегированный SQLite и CSV для запуска без скачивания исходных персональных записей. Сырые файлы игнорируются.

## 07 · Источник и лицензия

Yeh, I.-C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. [DOI: 10.24432/C55S3H](https://doi.org/10.24432/C55S3H), [официальная страница](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients). CC BY 4.0. Производные агрегаты и визуализации содержат атрибуцию; исходные строки не публикуются.

SHA256 скачанного ZIP: `56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602`.
