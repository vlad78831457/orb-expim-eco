#!/bin/sh
# Проверка orb-expim-eco: файлы, ссылки, секреты, схема узлов think/, сетка тестов, порчи (каждая — свой FAIL).
set -u
cd "$(dirname "$0")/.."
fail=0
err() { echo "FAIL: $*"; fail=1; }

for f in README.md CHANGELOG.md Makefile compose.yaml Dockerfile tests.edn think/README.md bsa/README.md docs/ARCHITECTURE.md; do
  [ -f "$f" ] || err "нет файла $f"
done
[ -f AGENTS.md ] || [ -f AGENTS_DUMY.md ] || err "нет AGENTS.md (или черновика AGENTS_DUMY.md)"

# Относительные ссылки в .md.
links=$(for md in $(find . -name '*.md' -not -path './.git/*'); do
  dir=$(dirname "$md")
  grep -o '](\([^)#]*\)[^)]*)' "$md" | sed 's/^](\([^)#]*\).*/\1/' | while read -r link; do
    case "$link" in ''|http://*|https://*|mailto:*) continue ;; esac
    [ -e "$dir/$link" ] || echo "$md → $link"
  done
done)
[ -z "$links" ] || err "битые ссылки: $links"

sh tools/secrets.sh . || err "секреты в файлах"
bb tools/status.clj --check || err "think: схема узлов"

# Сетка тестов: каждый файл репозитория — под правилом tests.edn (evo/docs/TESTS.md).
bb tools/grid.clj tests.edn > /dev/null || err "сетка тестов: файл вне сетки (bb tools/grid.clj)"
# Порча сетки: узкое правило — README.md вне сетки должен дать свой FAIL.
T=$(mktemp); echo '{:paths [["think/**" [:check]]]}' > "$T"
if bb tools/grid.clj "$T" 2>&1 | grep -q 'вне сетки tests.edn: README.md'; then echo "  ✓ поймано: файл вне сетки"; else echo "  ✗ не поймано: файл вне сетки"; fail=1; fi
rm -f "$T"

# Трассировка БСА: требование → тест; порча — ссылка на несуществующий тест даёт свой FAIL.
bb tools/trace.clj || err "трассировка требований"
T=$(mktemp -d); cp -r bsa tools "$T/"; mkdir -p "$T/src"; cp -r src/tests "$T/src/"
sed -i 's/test_reimport_is_noop/test_no_such_test/' "$T/bsa/aac-trebovaniya.edn"
if (cd "$T" && bb tools/trace.clj) 2>&1 | grep -q 'нет теста test_adapters.py::test_no_such_test'; then echo "  ✓ поймано: требование без теста"; else echo "  ✗ не поймано: требование без теста"; fail=1; fi
rm -rf "$T"

# Порчи — на копии репозитория; каждая должна дать свой FAIL схемы узлов.
corrupt() { # corrupt <что> <sed> <кусок FAIL>
  T=$(mktemp -d); cp -r tools think "$T/"; sed -i "$2" "$T/think/aaa-zamysel.edn"
  if cmp -s think/aaa-zamysel.edn "$T/think/aaa-zamysel.edn"; then echo "  ✗ порча не применилась: $1"; fail=1
  elif bb "$T/tools/status.clj" --check 2>&1 | grep '^FAIL' | grep -q -- "$3"; then echo "  ✓ поймано: $1"
  else echo "  ✗ не поймано: $1"; fail=1; fi
  rm -rf "$T"
}
corrupt "чужой :kind"            's/:kind :decision/:kind :wish/'          ":kind :wish"
corrupt "ссылка на нет узла"     's/:depends-on \[:aaa\/raw-new\]/:depends-on [:aaa\/nope]/' "нет узла :aaa/nope"
corrupt "статус не из схемы"    's/:status :done/:status :later/'      ":status :later"
corrupt "дата не из часов"       's/:ts "2026-12-21" :pillar \[:raw\]/:ts "21.12" :pillar [:raw]/' ":ts не ГГГГ-ММ-ДД"

[ "$fail" -eq 0 ] && echo "orb-expim-eco: ok"
exit "$fail"
