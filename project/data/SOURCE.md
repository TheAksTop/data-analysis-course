# Источник, состав и происхождение данных

**Набор:** CFPB/FFIEC — Home Mortgage Disclosure Act (HMDA), год 2023, District of Columbia (FIPS 11001), приобретение жилья. Единица наблюдения — опубликованная ипотечная запись с исходом 1, 2 или 3, а не уникальный заёмщик.

Использован оригинальный учебный файл decisions.csv из репозитория преподавателя [riasnoi/data-analysis-course](https://github.com/riasnoi/data-analysis-course), точная версия: [bf506ef4803f40107d6ede048f1b373ee45f5aed](https://github.com/riasnoi/data-analysis-course/tree/bf506ef4803f40107d6ede048f1b373ee45f5aed). Путь: lessons/01-introduction/data/decisions.csv. Данные перенесены без изменения содержания; контрольная сумма SHA-256: 496a279949f3b44f4ba28a38a7e63fecf9b9a75576da010bd151b2d430148531.

Первоначальный API-снимок, согласно [метаданным курса](https://github.com/riasnoi/data-analysis-course/blob/bf506ef4803f40107d6ede048f1b373ee45f5aed/lessons/01-introduction/data/manifest.json), получен 10.10.2026 15:44 UTC: [CSV от FFIEC/CFPB](https://files.ffiec.cfpb.gov/data-browser/datasets/2023/filtered-queries/one-year/bed07bd454bc0dde2005efef1d890750.csv). Параметры: год 2023, county 11001, loan_purpose 1, actions_taken 1,2,3,4,5. Первичный файл содержал 8 575 записей. Курс сформировал срез 6 830 строк с завершённым решением 1–3. Сама цель кредита задана при выгрузке и отдельной колонкой в decisions.csv не хранится. В проекте исходный CSV не нужен: предоставлен точный учебный срез для повторения всех расчётов без интернета.

| Поле | Смысл и единица |
|---|---|
| source_row | Номер строки исходного CSV; технический ключ, не идентификатор клиента |
| activity_year | Отчётный год |
| lei | Идентификатор организации |
| county_code | FIPS округа; текстовое поле |
| action_taken | 1 — выдано, 2 — одобрено без принятия, 3 — отказано |
| loan_amount | Сумма кредита или запрошенная сумма, USD |
| income | Годовой доход, тыс. USD; возможен пропуск и неположительное значение |

[Официальный источник HMDA](https://www.consumerfinance.gov/data-research/hmda/) · [Справочник полей FFIEC](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/) · [Документация API](https://ffiec.cfpb.gov/documentation/api/data-browser/) · [Условия использования CFPB](https://www.consumerfinance.gov/privacy/website-privacy-policy/).

Снимок предоставлен для публичного анализа. Издатель модифицирует данные для защиты приватности. Конкретная лицензия Creative Commons не заявляется. Учебные тексты и код преподавателя не копировались в репозиторий проекта; приведены только ссылки на требования и происхождение. Данные — реальные опубликованные записи, а не синтетические.
