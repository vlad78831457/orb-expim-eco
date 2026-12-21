;; Карта как код: bsa/karta/{moduli,dannye}.edn против репозитория. FAIL на каждое расхождение.
;; - модуль :есть ⇔ папка modules/<id>; у каждой части (core gateways api web modules/*) есть bsa/ think/ и тесты;
;; - модуль читает/пишет только данные из dannye.edn; manifest.json модуля зовёт зависимости, которые есть;
;; - каждая строка задания (7 направлений) покрыта модулем с :from :zadanie.
(require '[babashka.fs :as fs] '[clojure.edn :as edn] '[cheshire.core :as json] '[clojure.string :as str])
(let [mods (edn/read-string (slurp "bsa/karta/moduli.edn"))
      data (set (map :id (edn/read-string (slurp "bsa/karta/dannye.edn"))))
      dirs (set (map #(str (fs/file-name %)) (filter fs/directory? (fs/list-dir "modules"))))
      zadanie ["закупки и поступления товаров" "складской и товарный учёт" "продажи на маркетплейсах"
               "финансовую и управленческую отчётность" "аналитику эффективности товаров"
               "автоматизацию бизнес-процессов" "ИИ-ассистентов и агентов"]
      tasks (set (keep :task mods))
      parts (concat ["core" "gateways" "api" "web"] (map #(str "modules/" %) (sort dirs)))
      man (fn [d] (let [f (first (fs/glob (str "modules/" d) "src/expim/modules/*/manifest.json"))]
                    (when f (json/parse-string (slurp (str f)) true))))
      bad (concat
           (for [m mods :let [d (name (:id m))]
                 :when (not= (= :есть (:status m)) (contains? dirs d))]
             (str "модуль " d ": в карте " (:status m) ", а папка modules/" d (if (dirs d) " есть" " нет")))
           (for [d dirs :when (not (some #(= d (name (:id %))) mods))] (str "папка modules/" d " — нет в карте"))
           (for [m mods, x (concat (:reads m) (:writes m) (:needs m)) :when (not (data x))]
             (str "модуль " (name (:id m)) " → нет общих данных " x))
           (for [z zadanie :when (not (tasks z))]
             (str "направление задания без модуля: " z))
           (for [p parts, sub ["bsa" "think"] :when (not (fs/directory? (str p "/" sub)))] (str p ": нет " sub "/"))
           (for [p parts :when (empty? (concat (fs/glob p "tests/test_*.py") (fs/glob p "src/**.test.ts")))] (str p ": нет тестов"))
           (for [d dirs :let [m (man d)] :when (nil? m)] (str "modules/" d ": нет manifest.json"))
           (for [d dirs :let [m (man d)] :when m, dep (:depends m) :when (not (dirs dep))] (str "modules/" d ": зависит от нет модуля " dep)))]
  (doseq [b bad] (println (str "FAIL: карта: " b)))
  (println (format "карта: модулей %d (есть %d, план %d; из задания %d, нужны сверх — %d), общих данных %d"
                   (count mods) (count (filter #(= :есть (:status %)) mods)) (count (filter #(= :план (:status %)) mods))
                   (count (filter #(= :zadanie (:from %)) mods)) (count (filter #(= :nuzhen (:from %)) mods)) (count data)))
  (System/exit (if (seq bad) 1 0)))
