;; Сетка тестов: каждый файл репозитория — под правилом :paths (evo/docs/TESTS.md).
;; bb tools/grid.clj [tests.edn] — FAIL на каждый файл вне сетки, код 1.
(require '[babashka.fs :as fs] '[clojure.edn :as edn])
(let [g (edn/read-string (slurp (or (first *command-line-args*) "tests.edn")))
      fsys (java.nio.file.FileSystems/getDefault)
      ms (map #(.getPathMatcher fsys (str "glob:" (first %))) (:paths g))
      files (->> (fs/glob "." "**" {:hidden true}) (filter fs/regular-file?)
                 (map #(str (fs/relativize (fs/absolutize ".") (fs/absolutize %))))
                 (remove #(re-find #"^\.git/" %)))
      miss (remove (fn [f] (some #(.matches % (fs/path f)) ms)) files)]
  (doseq [f miss] (println (str "FAIL: вне сетки tests.edn: " f)))
  (System/exit (if (seq miss) 1 0)))
