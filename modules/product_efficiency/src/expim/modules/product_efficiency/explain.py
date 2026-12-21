"""«Почему так?» по артикулу. Считает код, модель только пересказывает.

Без ключа — разбор по правилам. С ANTHROPIC_API_KEY — те же цифры и выводы правил уходят в Claude, он пишет
ответ собственнику; если модель недоступна — возвращается разбор по правилам.
"""
import json
import os

from .calc import Row


def rules(row: Row) -> list[str]:
    out = []
    if row.unit_cost is None:
        return ["Нет закупок по артикулу — себестоимость неизвестна: внесите закупку, иначе маржа завышена."]
    if row.revenue <= 0:
        return ["Нет выручки за период."]
    share = lambda x: x / row.revenue * 100
    if row.margin < 0:
        out.append(f"Убыток {abs(row.margin):,.0f} ₽: расходы больше выручки.".replace(",", " "))
    parts = {"себестоимость": row.cogs, "комиссия площадки": row.commission, "логистика": row.logistics}
    top = max(parts, key=parts.get)
    out.append(f"Главная статья расходов — {top}: {share(parts[top]):.0f} % выручки.")
    if share(row.commission) > 25:
        out.append("Комиссия выше 25 % — проверьте категорию и тариф площадки.")
    if row.net_qty and row.logistics / max(row.net_qty, 1) > 0.15 * (row.revenue / max(row.net_qty, 1)):
        out.append("Логистика на штуку выше 15 % цены — проверьте габариты, склад отгрузки, долю возвратов.")
    if row.sold and row.returned / row.sold > 0.1:
        out.append(f"Возвраты {row.returned / row.sold * 100:.0f} % продаж — проверьте карточку и качество.")
    if row.margin_pct is not None and row.margin >= 0:
        out.append(f"Маржа {row.margin_pct * 100:.0f} %, ROI {((row.roi or 0) * 100):.0f} %.")
    return out


def explain(row: Row) -> dict:
    facts = rules(row)
    answer = {"sku": row.sku, "mp": row.mp, "numbers": row.as_dict(), "rules": facts, "source": "rules"}
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return answer
    try:
        import anthropic  # необязательная зависимость: без неё — разбор по правилам

        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=os.environ.get("EXPIM_MODEL", "claude-haiku-5-5"),
            max_tokens=400,
            system="Ты аналитик продавца на маркетплейсах. Отвечай по-русски, 3–4 предложения, только по данным; "
                   "цифры не придумывай и не пересчитывай.",
            messages=[{"role": "user", "content": "Почему у товара такая экономика и что сделать?\n"
                       + json.dumps({"цифры": row.as_dict(), "выводы_правил": facts}, ensure_ascii=False)}],
        )
        answer["text"] = "".join(b.text for b in msg.content if b.type == "text")
        answer["source"] = "claude"
    except Exception as e:  # модель — украшение, не опора: отчёт работает и без неё
        answer["llm_error"] = type(e).__name__
    return answer
