# VERMARE · Пентхаус 01

Рабочая сцена проекта находится в [Vermare_Crest_01_Detail.blend](../blender/Vermare_Crest_01_Detail.blend). Откройте её в Blender 5.3. Внутри собраны башня, окружение, новая жилая часть, мебель, свет, материалы и анимированная камера Camera_Hero. Текстуры упакованы. В браузер передаются видео, статичные ракурсы и отдельная облегчённая модель фасада.

Это демонстрация концепции. Вид города, план, стороны света и планировка условные. Для коммерческой презентации сверьте их с чертежами, видами из окон и спецификациями заказчика. Цифры проекта и PDF остались от предыдущей версии.

## Просмотр на этом ПК

Запустите из корня проекта `npm run dev` для разработки или `npm run build` и затем `npm run preview` для просмотра собранной версии. В терминале будет указан локальный адрес. Если уже запущен предварительный просмотр, после сборки достаточно обновить вкладку.

* Прокрутка управляет движением камеры в обе стороны.
* «Смотреть тур» запускает 26-секундный фильм. У него есть пауза и полноэкранный режим.
* «План квартиры» перемещает камеру к виду, отмеченному на схеме. На телефоне доступны стрелки перехода.
* «Рассмотреть» открывает дополнительный ракурс из той же трёхмерной сцены. Масштаб меняется нажатием на снимок. Стрелки переключают изображения. Escape возвращает в тур.

## Маршрут

| Глава | Первый кадр | Остановка | Файл |
|---|---:|---:|---|
| Панорама | 1 | 1 | [creek.jpg](../public/media/crest-01/creek.jpg) |
| Башня | 68 | 95 | [crown.jpg](../public/media/crest-01/crown.jpg) |
| Гостиная | 146 | 174 | [salon.jpg](../public/media/crest-01/salon.jpg) |
| Кухня | 227 | 267 | [dining.jpg](../public/media/crest-01/dining.jpg) |
| Спальня | 321 | 348 | [suite.jpg](../public/media/crest-01/suite.jpg) |
| Ванная | 416 | 452 | [bath.jpg](../public/media/crest-01/bath.jpg) |
| Терраса | 484 | 518 | [terrace.jpg](../public/media/crest-01/terrace.jpg) |

[Настройки квартиры](../src/data/crest-01.json) задают число кадров, частоту, заголовки, начало каждой главы и остановки. Поле `focus` хранит пары «кадр, процент по горизонтали» для портретной версии. [Схема](../src/components/TourPlan.astro) привязана к идентификаторам комнат. [Видеопроигрыватель](../src/scripts/heroCinema.ts) связывает прокрутку, план и переключение глав.

## Обновление медиаматериалов

Для просмотра и редактирования сайта Blender не требуется. Для повторного рендера из упакованной сцены задайте новую папку вывода. В сцене отключена перезапись существующих кадров. Потребуются Blender 5.3, FFmpeg и FFprobe.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$scene = 'blender/Vermare_Crest_01_Detail.blend'
& $blender -b --factory-startup --disable-autoexec $scene -o '//renders_v5/master/####' -s 1 -e 520 -a
& $blender -b --factory-startup --disable-autoexec $scene --python-exit-code 1 --python blender/stills_v4.py -- 1920 12 blender/renders_v5/gallery cycles all
& $blender -b --factory-startup --disable-autoexec $scene --python-exit-code 1 --python blender/verify_tour.py
.\scripts\encode-tour.ps1 -Renders blender/renders_v5
npm run build
```

[Кодировщик](../scripts/encode-tour.ps1) формирует два MP4, семь стоп-кадров и копирует пять дополнительных ракурсов в `public/media/crest-01/`. Чтобы собрать сайт из уже готовых медиа, достаточно `npm run build`.

## Следующая квартира

1. Создайте копию сцены и задайте собственную камеру. Используйте тот же объект здания и то же положение города. Выберите новые точки маршрута по чертежам.
2. Создайте отдельный JSON с новым идентификатором в `src/data`. Сохраните два внешних вида перед комнатами и сверьте номера кадров. Если изменились комнаты, обновите схему и её координаты, дополнительные ракурсы в `stills_v4.py` и тесты маршрута.
3. Соберите медиа в отдельный каталог командой `scripts/encode-tour.ps1 -Tour crest-02 -Renders blender/renders_flat02`. В `src/data/project.ts` сейчас импортируется один JSON. Для показа нескольких вариантов одновременно нужен выбор квартиры на странице и отдельная схема для каждого варианта.
4. Перед публикацией проверьте английские и русские подписи, внешний вид на телефоне, галерею и соответствие досье. В текущей демоверсии форма копирует текст заявки, отправка в CRM не подключена.

## Материалы сцены

Геометрия башни и исходная гостиная взяты из локального проекта. Маршрут, новое крыло, текстиль и детали собраны в Blender. Для восстановления промежуточных стадий сохранены скрипты `tour_v3.py`, `skyline_v3.py`, `suite_v3.py`, `refine_v4.py` и `finish_v4.py`. Основной файл для дальнейшего редактирования — упакованная сцена Detail.

В сцену включены материалы и модели [Poly Haven по лицензии CC0](https://polyhaven.com/license). Ссылки на исходники приведены для повторного использования.

- [american_walnut_veneer](https://polyhaven.com/a/american_walnut_veneer)
- [rough_linen](https://polyhaven.com/a/rough_linen)
- [marble_01](https://polyhaven.com/a/marble_01)
- [potted_plant_01](https://polyhaven.com/a/potted_plant_01)
- [potted_plant_02](https://polyhaven.com/a/potted_plant_02)
- [potted_plant_04](https://polyhaven.com/a/potted_plant_04)
- [dining_chair_02](https://polyhaven.com/a/dining_chair_02)
- [modern_arm_chair_01](https://polyhaven.com/a/modern_arm_chair_01)
- [tea_set_01](https://polyhaven.com/a/tea_set_01)
- [croissant](https://polyhaven.com/a/croissant)
- [lemon](https://polyhaven.com/a/lemon)
- [food_lime_01](https://polyhaven.com/a/food_lime_01)
- [jug_01](https://polyhaven.com/a/jug_01)
- [wicker_basket_01](https://polyhaven.com/a/wicker_basket_01)
