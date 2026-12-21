#!/bin/sh
# Проверка orb-expim-eco: файлы, ссылки, секреты, схема узлов think/ всех частей, сетка тестов, трассировка, карта модулей, порчи.
set -u
cd "$(dirname "$0")/.."
fail=0
err() { echo "FAIL: $*"; fail=1; }

for f in README.md CHANGELOG.md Makefile compose.yaml Dockerfile web/Dockerfile tests.edn think/README.md bsa/README.md bsa/karta/moduli.edn bsa/karta/dannye.edn docs/ARCHITECTURE.md docs/GATEWAYS.md db/README.md; do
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
T=$(mktemp -d); cp -r bsa tools gateways "$T/"
sed -i 's/test_reimport_is_noop/test_no_such_test/' "$T/gateways/bsa/aad-trebovaniya.edn"
if (cd "$T" && bb tools/trace.clj) 2>&1 | grep -q 'нет теста test_csv_files.py::test_no_such_test'; then echo "  ✓ поймано: требование без теста"; else echo "  ✗ не поймано: требование без теста"; fail=1; fi
rm -rf "$T"

# Карта модулей и общих данных против репозитория; порчи — модуль из плана объявлен готовым, модуль читает чужие данные.
bb tools/karta.clj || err "карта модулей"
karta() { # karta <что> <sed для moduli.edn> <кусок FAIL>
  T=$(mktemp -d); tar --exclude=./.git --exclude='*/node_modules' -cf - . | (cd "$T" && tar xf -)
  sed -i "$2" "$T/bsa/karta/moduli.edn"
  if (cd "$T" && bb tools/karta.clj) 2>&1 | grep -q -- "$3"; then echo "  ✓ поймано: $1"; else echo "  ✗ не поймано: $1"; fail=1; fi
  rm -rf "$T"
}
karta "модуль из плана объявлен готовым" 's/{:id :sales              :status :план/{:id :sales :status :есть/' "модуль sales: в карте :есть, а папка modules/sales нет"
karta "модуль читает нет таких данных"   's/:reads \[:listing :product :fact\] :writes \[:listing\]/:reads [:orders] :writes [:listing]/' "нет общих данных :orders"
karta "направление задания без модуля"   's/:task "ИИ-ассистентов и агентов"//' "направление задания без модуля: ИИ-ассистентов и агентов"

# Сетка выбирает тесты по изменённому: правка ядра задевает модули и api, правка веба — только веб.
picked=$(echo core/src/expim/core/contracts.py | bb tools/grid.clj tests.edn --pick | tr '\n' ' ')
case "$picked" in *modules/catalog/tests*api/tests*) echo "  ✓ сетка: ядро → модули и api" ;; *) err "сетка: правка ядра не задела модули: $picked" ;; esac
picked=$(echo web/src/App.tsx | bb tools/grid.clj tests.edn --pick | tr '\n' ' ')
case "$picked" in *pytest*) err "сетка: правка веба гоняет pytest: $picked" ;; *web-test*) echo "  ✓ сетка: веб → только веб" ;; *) err "сетка: правка веба без web-test: $picked" ;; esac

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
