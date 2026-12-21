;; Трассировка требований: bsa/*.edn → :checks → тест в src/tests есть? Сводка и FAIL на битую ссылку.
;; bb tools/trace.clj [папка-тестов]
(require '[babashka.fs :as fs] '[clojure.edn :as edn] '[clojure.string :as str])
(let [tests-dir (or (first *command-line-args*) "src/tests")
      reqs (mapcat #(edn/read-string (slurp (str %))) (sort (fs/glob "bsa" "*.edn")))
      raw (set (map #(str/replace (str (fs/file-name %)) #"\.[a-z]+$" "") (fs/list-dir "bsa/raw")))
      has? (fn [c] (let [[f fn] (str/split c #"::")]
                     (and fn (fs/exists? (fs/path tests-dir f))
                          (re-find (re-pattern (str "(?m)^def " fn "\\(")) (slurp (str (fs/path tests-dir f)))))))
      bad (concat (for [r reqs, c (:checks r) :when (not (has? c))] (str (:id r) " → нет теста " c))
                  (for [r reqs :when (not (raw (:from r)))] (str (:id r) " → нет сырья bsa/raw/" (:from r)))
                  (for [r reqs :when (not (#{:business :system} (:class r)))] (str (:id r) " → :class — :business или :system")))
      tested (count (filter (comp seq :checks) reqs))]
  (doseq [b bad] (println (str "FAIL: " b)))
  (println (format "требований %d — проверено тестом %d, пожеланий %d (бизнес %d, система %d)"
                   (count reqs) tested (- (count reqs) tested)
                   (count (filter #(= :business (:class %)) reqs)) (count (filter #(= :system (:class %)) reqs))))
  (System/exit (if (seq bad) 1 0)))
