#!/usr/bin/env bb
;; Облако мысли orb-expim-eco: think/<индекс>-<суть>.edn — вектор узлов (формат — think/README.md).
;;   bb tools/status.clj          — открытое: ждёт тебя, проверить, хвосты, план, идеи
;;   bb tools/status.clj --check  — проверка схемы и ссылок; код 1 при ошибках
;; Файлы-документы до формата узлов (карта, а не вектор) — в legacy: читаются, но не проверяются.
(require '[babashka.fs :as fs] '[clojure.edn :as edn] '[clojure.string :as str])

(def kinds    #{:canon :idea :decision :plan :task :tail :check :measure :question})
(def statuses #{:open :todo :doing :wait-vlad :ready-to-check :done :deferred :superseded :rejected :active})
(def pillars  #{:raw :req :arch :plan :method :agent :projects :think})
(def ref-keys [:depends-on :checks :verifies :supersedes :by :plan])
(def legacy   #{})

(def root (str (fs/parent (fs/parent (fs/absolutize *file*)))))
(defn as-vec [x] (cond (nil? x) [] (coll? x) (vec x) :else [x]))

(defn load-files []
  (for [f (sort (map str (fs/glob root "{think,*/think,modules/*/think}/*.edn")))]
    {:file (str (fs/relativize root f)) :data (edn/read-string (slurp f))}))

(defn nodes [files]
  (for [{:keys [file data]} files :when (vector? data), n data] (assoc n ::file file)))

(defn problems [files]
  (let [ns (nodes files)
        ids (set (map :id ns))
        measured (set (mapcat (comp as-vec :verifies) (filter #(= :measure (:kind %)) ns)))]
    (concat
     (for [{:keys [file data]} files
           :when (not (or (vector? data) (legacy file)))]
       (str file ": нужен вектор узлов"))
     (for [{:keys [file]} files
           :when (and (not (legacy file)) (not (re-matches #"[a-z]{3}-[a-z0-9-]+\.edn" (str (fs/file-name file)))))]
       (str file ": имя — <индекс из трёх букв>-<суть>.edn"))
     (for [[id c] (frequencies (map :id ns)) :when (> c 1)] (str "повтор " id))
     (for [n ns
           msg (concat
                [(when-not (keyword? (:id n)) "нет :id")
                 (when (and (keyword? (:id n))
                            (not= (namespace (:id n)) (first (str/split (str (fs/file-name (::file n))) #"-"))))
                   ":id — :<индекс файла>/<суть>")
                 (when-not (re-matches #"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?" (str (:ts n))) ":ts не ГГГГ-ММ-ДД")
                 (when-not (kinds (:kind n)) (str ":kind " (:kind n) " не из " (sort kinds)))
                 (when-not (statuses (:status n)) (str ":status " (:status n) " не из схемы"))
                 (when-not (and (seq (:pillar n)) (every? pillars (:pillar n))) (str ":pillar — из " (sort pillars)))
                 (when (str/blank? (:summary n)) "нет :summary")
                 (when (> (count (str (:summary n))) 200) ":summary длиннее 200 знаков — подробности в :why")
                 (when (and (= :superseded (:status n)) (not (:by n))) ":superseded без :by")
                 (when (and (= :question (:kind n)) (= :done (:status n)) (nil? (:answer n))) "вопрос :done без :answer")
                 (when (and (= :task (:kind n)) (= :done (:status n)) (seq (:checks n))
                            (not (every? measured (:checks n))))
                   "задача :done без :measure по её :checks")
                 (when-let [r (:ref n)]
                   (when-not (or (str/starts-with? (str r) "http") (fs/exists? (fs/path root (str r))))
                     (str ":ref → нет файла " r)))]
                (for [k ref-keys, r (as-vec (get n k)) :when (not (ids r))] (str k " → нет узла " r)))
           :when msg]
       (str (::file n) " " (:id n) ": " msg)))))

(def sections
  [["Ждёт тебя" #(= :wait-vlad (:status %))]
   ["Проверить" #(= :ready-to-check (:status %))]
   ["Хвосты"    #(and (= :tail (:kind %)) (= :open (:status %)))]
   ["План"      #(and (#{:plan :task} (:kind %)) (#{:open :todo :doing} (:status %)))]
   ["Идеи"      #(and (= :idea (:kind %)) (= :open (:status %)))]])

(let [files (load-files), ps (problems files)]
  (if (some #{"--check"} *command-line-args*)
    (do (doseq [p ps] (println (str "FAIL: " p)))
        (System/exit (if (seq ps) 1 0)))
    (let [ns (nodes files)]
      (println (str "# orb-expim-eco — открытое (узлов " (count ns) "; документов до формата: "
                    (count (filter (comp legacy :file) files)) ")"))
      (doseq [[title pred] sections
              :let [xs (filter pred ns)] :when (seq xs)]
        (println (str "\n## " title "\n"))
        (doseq [n xs] (println (str "- `" (subs (str (:id n)) 1) "` " (:summary n)))))
      (when (seq ps) (println (str "\n## Ошибки схемы: " (count ps) " — bb tools/status.clj --check"))))))
