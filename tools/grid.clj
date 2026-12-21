;; Сетка тестов (evo/docs/TESTS.md).
;; bb tools/grid.clj [tests.edn]          — FAIL на каждый файл репозитория вне сетки, код 1.
;; bb tools/grid.clj tests.edn --pick     — читает список изменённых файлов со stdin, печатает команды :run нужных тестов.
(require '[babashka.fs :as fs] '[clojure.edn :as edn] '[clojure.string :as str])
(let [[path & flags] *command-line-args*
      g (edn/read-string (slurp (or path "tests.edn")))
      fsys (java.nio.file.FileSystems/getDefault)
      rules (map (fn [[glob ids]] [(.getPathMatcher fsys (str "glob:" glob)) ids]) (:paths g))
      ids-of (fn [f] (some (fn [[m ids]] (when (.matches m (fs/path f)) ids)) rules))]
  (if (some #{"--pick"} flags)
    (let [changed (remove str/blank? (str/split-lines (slurp *in*)))
          picked (set (concat (:always g) (mapcat #(or (ids-of %) (:always g)) changed)))
          runs (for [[id {:keys [run]}] (:tests g) :when (picked id)] run)]
      (run! println runs))
    (let [files (->> (fs/glob "." "**" {:hidden true}) (filter fs/regular-file?)
                     (map #(str (fs/relativize (fs/absolutize ".") (fs/absolutize %))))
                     (remove #(re-find #"^\.git/|(^|/)node_modules/|(^|/)dist/" %)))
          miss (remove ids-of files)]
      (doseq [f miss] (println (str "FAIL: вне сетки tests.edn: " f)))
      (System/exit (if (seq miss) 1 0)))))
