;; Трассировка требований: {bsa,*/bsa,modules/*/bsa}/*.edn → :checks → тест есть? Сводка по частям и FAIL на битую ссылку.
;; :checks "файл::функция" — в папке tests/ рядом с bsa/ этой части; "путь/от/корня::функция" — от корня.
;; :from — имя файла сырья в bsa/raw/ корня или части.
(require '[babashka.fs :as fs] '[clojure.edn :as edn] '[clojure.string :as str])
(let [files (sort (map str (fs/glob "." "{bsa,*/bsa,modules/*/bsa}/*.edn")))
      part (fn [f] (str (fs/parent (fs/parent f))))
      reqs (for [f files, r (edn/read-string (slurp f))] (assoc r ::part (part f)))
      stem #(str/replace (str (fs/file-name %)) #"\.[a-z]+$" "")
      raw (set (map stem (concat (fs/glob "." "bsa/raw/*") (fs/glob "." "*/bsa/raw/*") (fs/glob "." "modules/*/bsa/raw/*"))))
      has? (fn [r c] (let [[f fn] (str/split c #"::")
                           re (if (str/ends-with? f ".ts") (str "it\\(\"" (java.util.regex.Pattern/quote fn)) (str "(?m)^def " fn "\\("))
                           p (if (str/includes? f "/") (fs/path f) (fs/path (::part r) "tests" f))]
                       (and fn (fs/exists? p) (re-find (re-pattern re) (slurp (str p))))))
      bad (concat (for [r reqs, c (:checks r) :when (not (has? r c))] (str (:id r) " → нет теста " c))
                  (for [r reqs :when (not (raw (:from r)))] (str (:id r) " → нет сырья bsa/raw/" (:from r)))
                  (for [r reqs :when (not (#{:business :system} (:class r)))] (str (:id r) " → :class — :business или :system")))]
  (doseq [b bad] (println (str "FAIL: " b)))
  (doseq [[p rs] (sort-by key (group-by ::part reqs)), :let [t (count (filter (comp seq :checks) rs))]]
    (println (format "  %-34s требований %2d — тестом %2d, пожеланий %d" (str/replace p #"^\./" "") (count rs) t (- (count rs) t))))
  (let [t (count (filter (comp seq :checks) reqs))]
    (println (format "требований %d — проверено тестом %d, пожеланий %d (бизнес %d, система %d)"
                     (count reqs) t (- (count reqs) t)
                     (count (filter #(= :business (:class %)) reqs)) (count (filter #(= :system (:class %)) reqs)))))
  (System/exit (if (seq bad) 1 0)))
