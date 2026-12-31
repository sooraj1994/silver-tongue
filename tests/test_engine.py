import json
import statistics

import pytest

from game import data as D
from game.engine import SHELF, Game, Judgement as J


def fresh(seed=1, **kw):
    g = Game(seed, **kw)
    g.new()
    g.open_shop()
    return g


def seat(g, side):
    while True:
        g.haggle = g.customer = None
        g.shop.served = 0
        g.next_customer()
        if g.customer.side == side and not g.haggle.missing:
            return g.haggle


@pytest.mark.parametrize("side,sign", [("buy", 1), ("sell", -1)])
def test_offers_never_pass_hidden_limit(side, sign):
    for seed in range(150):
        g = fresh(seed)
        h = seat(g, side)
        last = h.offer
        for _ in range(12):
            ask = round(h.value * (1.6 if sign > 0 else .3))
            b = g.react(J(price=ask, intent="offer", argument=g.rng.randint(0, 3)))
            if b.over:
                break
            assert sign * (h.offer - h.limit) <= 1e-6
            assert sign * (h.offer - last) >= 0
            if side == "buy":
                assert h.offer <= g.customer.purse
            last = h.offer


def test_absurd_price_never_accepted():
    g = fresh()
    seat(g, "buy")
    for _ in range(20):
        b = g.react(J(price=1_000_000, intent="offer", argument=3, tone="friendly"))
        assert b.kind != "agree"
        if b.over:
            return
    pytest.fail("customer never lost patience")


def test_generous_price_is_taken_at_once():
    g = fresh()
    h = seat(g, "buy")
    assert g.react(J(price=max(1, h.offer - 1), intent="offer")).kind == "agree"


def test_deal_moves_gold_stock_and_profit():
    g = fresh()
    h = seat(g, "buy")
    gold, uid, cost = g.shop.gold, h.item.uid, h.item.cost
    g.react(J(intent="accept"))
    r = g.close_deal()
    assert g.shop.gold == gold + r["price"] and r["profit"] == r["price"] - cost
    assert uid not in [i.uid for i in g.shop.stock]


def test_cannot_buy_without_gold_or_space():
    g = fresh()
    seat(g, "sell")
    g.shop.gold = 0
    assert "gold" in g.can_close()
    g.shop.gold = 9999
    g.shop.stock = [g._item("bread") for _ in range(SHELF)]
    assert "full" in g.can_close()


def test_rudeness_drives_customers_off_and_costs_reputation():
    g = fresh()
    seat(g, "buy")
    rep = g.shop.reputation
    while not g.react(J(tone="rude")).over:
        pass
    g.walk_out()
    assert g.shop.reputation < rep


@pytest.mark.parametrize("rep,absent", [(0, "bronze"), (27, "merchant"), (50, "gold"), (59, "minor"), (79, "high")])
def test_reputation_gates_customers(rep, absent):
    g = fresh()
    g.shop.reputation = rep
    seen = {g._pick_rank()["id"] for _ in range(3000)}
    assert absent not in seen
    g.shop.reputation = D.RANK[absent]["rep"]
    assert absent in {g._pick_rank()["id"] for _ in range(3000)}


def test_client_never_sees_secrets():
    g = fresh()
    seat(g, "sell")
    g.haggle.item.stolen = True
    text = json.dumps(g.view())
    for word in ("reputation", "limit", "purse", "motive", "stolen", "urgency", "known", "hot_goods", "personality"):
        assert word not in text


def test_save_round_trip(tmp_path):
    g = fresh(save=tmp_path / "s.json")
    b = Game(save=tmp_path / "s.json")
    assert b.load() and b.view() == g.view()


def test_broken_save_is_refused(tmp_path):
    (tmp_path / "s.json").write_text("{nope")
    assert not Game(save=tmp_path / "s.json").load()


def test_unpaid_rent_twice_is_bankruptcy():
    g = fresh()
    g.shop.gold = 0
    g.end_day()
    assert g.shop.phase == "morning"
    g.open_shop()
    g.shop.gold = 0
    g.end_day()
    assert g.shop.phase == "bankrupt"


def seat_missing(g):
    while True:
        g.haggle = g.customer = None
        g.shop.served = 0
        g.next_customer()
        if g.haggle.missing:
            return g.haggle


def test_some_buyers_want_what_you_lack():
    g = fresh()
    n = 0
    for _ in range(600):
        g.haggle = g.customer = None
        g.shop.served = 0
        g.next_customer()
        if g.haggle.missing:
            n += 1
            assert g.haggle.item.key not in {i.key for i in g.shop.stock}
            assert g.can_close() and g.view()["customer"]["offer"] is None
    assert 40 < n < 160


def test_missing_item_never_sells_and_costs_no_reputation():
    g = fresh()
    seat_missing(g)
    rep, gold = g.shop.reputation, g.shop.gold
    while True:
        b = g.react(J(intent="accept", price=None))
        assert b.kind in ("missing", "leave")
        if b.over:
            break
    g.walk_out()
    assert (g.shop.reputation, g.shop.gold) == (rep, gold)


def test_substitute_opens_a_normal_haggle():
    g = fresh()
    seat_missing(g)
    patience = g.haggle.patience
    b = g.show(g.shop.stock[4].uid)
    assert b.kind == "offer" and not g.haggle.missing and g.haggle.patience == patience and g.can_close() is None


@pytest.mark.parametrize("text,want", [
    ("I have no sword, but this dagger is sharp.", "dagger"), ("Sorry, we don't have any.", None),
    ("Would a healing potion do?", "potion_heal"), ("We don't have any helmets", None),
    ("How about some boots?", "boots"), ("Some rope perhaps, or nothing?", "rope"), ("What is it for?", None),
])
def test_spoken_substitute(text, want):
    item = fresh().spoken_offer(text)
    assert (item.key if item else None) == want


def test_only_the_chosen_roles_and_only_nobles_are_rich():
    g = fresh()
    g.shop.reputation = 100
    purses = {}
    for _ in range(1500):
        g.haggle = g.customer = None
        g.shop.served = 0
        g.next_customer()
        c = g.customer
        low, high = c.info["purse"]
        assert low <= c.purse <= high and g.haggle.limit <= max(c.purse, g.haggle.limit * (c.side == "sell"))
        purses.setdefault(c.info["faction"], []).append(c.purse)
    assert set(purses) == {"civilian", "adventurer", "noble"}
    assert min(purses["noble"]) > 2 * max(purses["civilian"] + purses["adventurer"])
    assert all(len(set(p)) > 15 for p in purses.values())


def test_far_over_budget_storms_out():
    def rate(times):
        out = 0
        for seed in range(120):
            g = fresh(seed)
            h = seat(g, "buy")
            b = g.react(J(price=round(h.limit * times) + 8, intent="offer"))
            out += b.over and h.offended and h.mood < 0
        return out / 120
    assert rate(1.1) < .1 and .2 < rate(2) < .85 and rate(3.2) == 1


def play(seed, days, greed, skill):
    """A bot shopkeeper. greed: how far above/below value it asks. skill: argument strength."""
    g = Game(seed)
    g.new()
    tiers = set()
    for _ in range(days):
        if g.shop.phase == "bankrupt":
            break
        for i in list(g.shop.cart):
            if len(g.shop.stock) < 7 and i.cost < g.shop.gold * .4:
                g.buy_cart(i.uid)
        g.open_shop()
        while not g.day_over:
            assert g.next_customer()
            tiers.add(g.customer.rank)
            if g.haggle.missing:                 # show the best thing they might like, or let them go
                fits = [i for i in g.shop.stock if i.category in g.customer.info["likes"]]
                if not fits:
                    g.walk_out(dismissed=True)
                    continue
                g.show(max(fits, key=g.market).uid)
            h, buy = g.haggle, g.customer.side == "buy"
            ask = h.value * (1 + greed if buy else 1 - greed)
            while True:
                good = h.offer >= max(h.value * .97, h.item.cost * 1.05) if buy else h.offer <= h.value * .8
                b = g.react(J(intent="accept") if good and h.patience <= 3
                            else J(price=max(1, round(ask)), intent="offer", argument=g.rng.randint(0, skill)))
                if b.over:
                    g.walk_out()
                    break
                if b.kind == "agree":
                    ok = g.can_close() is None and (buy or h.offer < h.value * .95)
                    g.close_deal() if ok else g.walk_out(dismissed=True)
                    break
                ask += (h.offer - ask) * .25
        g.end_day()
    return g, tiers


def test_economy_is_winnable_and_rewards_skill():
    median = statistics.median
    charming, plain, greedy = ([play(s, 25, g, k) for s in range(40)] for g, k in [(.3, 3), (.3, 0), (1.2, 0)])
    stats = {}
    for name, runs in dict(charming=charming, plain=plain, greedy=greedy).items():
        stats[name] = dict(profit=median(g.shop.profit_total for g, _ in runs),
                           rep=median(g.shop.reputation for g, _ in runs),
                           broke=sum(g.shop.phase == "bankrupt" for g, _ in runs))
        print(name, stats[name])
    for d in (5, 10, 15):
        r = [play(s, d, .3, 2)[0].shop for s in range(40)]
        print(d, "profit", median(x.profit_total for x in r), "rep", median(x.reputation for x in r), "gold", median(x.gold for x in r))
    assert stats["charming"]["profit"] > 1.2 * stats["plain"]["profit"] > 1.2 * stats["greedy"]["profit"]
    assert stats["charming"]["rep"] > stats["greedy"]["rep"]
    assert stats["charming"]["broke"] <= 4
    assert sum("minor" in t for _, t in charming) >= 10
