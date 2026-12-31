"""The rules. Every number in the game is decided here; the language model only judges and speaks."""
from __future__ import annotations

import json
import math
import random
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import accents, data as D

CUSTOMERS_PER_DAY = 5
SHELF = 12
START_GOLD = 200
START_REP = 15.0
MISSING_CHANCE = .22     # how often a buyer wants something you don't stock
STORM_AT = 1.5            # asking this many times a buyer's limit may make them storm out; 3x always does


@dataclass
class Item:
    uid: int
    key: str
    quality: str = "sound"
    cost: int = 0
    stolen: bool = False

    @property
    def category(self): return D.ITEMS[self.key][1]
    @property
    def name(self): return D.ITEMS[self.key][0]
    @property
    def label(self): return self.name if self.quality == "sound" else f"{self.quality.title()} {self.name}"


@dataclass
class Customer:
    name: str
    gender: str
    race: str
    rank: str
    personality: str
    side: str            # "buy": wants to buy from the player. "sell": wants to sell.
    motive: str
    urgency: float
    purse: int
    knowledge: float     # 1 = knows the market exactly
    voice: str
    accent: str
    look_seed: int
    skin: str
    hair: str

    @property
    def info(self): return D.RANK[self.rank]
    @property
    def nature(self): return next(p for p in D.PERSONALITIES if p["id"] == self.personality)


@dataclass
class Haggle:
    item: Item
    value: int           # true market value
    limit: float         # hidden: the worst price this customer will accept
    offer: int           # the price the customer currently stands by
    patience: int
    max_patience: int
    mood: int = 0
    rounds: int = 0
    questions: int = 0
    persuaded: float = 0.0
    agreed: int | None = None
    asked: int | None = None
    offended: bool = False
    missing: bool = False  # the shop doesn't have what they asked for


@dataclass
class Judgement:
    price: int | None = None
    intent: str = "chat"   # offer, accept, refuse, question, chat, goodbye
    argument: int = 0      # 0..3
    tone: str = "neutral"  # rude, neutral, friendly


@dataclass
class Beat:
    """What happened, and what the customer must now say."""
    kind: str
    direction: str
    price: int | None = None
    over: bool = False


@dataclass
class Shop:
    gold: int = START_GOLD
    reputation: float = START_REP
    day: int = 1
    served: int = 0
    phase: str = "morning"          # morning, open, closed, bankrupt
    stock: list = field(default_factory=list)
    cart: list = field(default_factory=list)
    news: int = 0
    next_uid: int = 1
    profit_today: int = 0
    profit_total: int = 0
    deals: int = 0
    missed_rent: int = 0
    known: list = field(default_factory=list)
    hot_goods: list = field(default_factory=list)
    report: dict = field(default_factory=dict)


def nice(x: float) -> int:
    step = 1 if x < 60 else 5 if x < 1000 else 10 if x < 3000 else 50
    return max(1, int(round(x / step) * step))


class Game:
    def __init__(self, seed=None, save: Path | None = None):
        self.rng = random.Random(seed)
        self.save_path = save
        self.shop = Shop()
        self.customer: Customer | None = None
        self.haggle: Haggle | None = None

    # ---- lifecycle -------------------------------------------------------
    def new(self):
        self.shop = Shop()
        self.customer = self.haggle = None
        for key in D.START_STOCK:
            self.shop.stock.append(self._item(key, "sound", cost=round(D.ITEMS[key][2] * .7)))
        self.shop.known = [r["id"] for r in D.RANKS if r["rep"] <= START_REP and r["faction"] in D.ROLES]
        self._fill_cart()
        self.save()

    def save(self):
        if self.save_path:
            self.save_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.save_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self.shop)))
            tmp.replace(self.save_path)

    def load(self) -> bool:
        try:
            raw = json.loads(self.save_path.read_text())
            raw["stock"] = [Item(**i) for i in raw["stock"]]
            raw["cart"] = [Item(**i) for i in raw["cart"]]
            self.shop = Shop(**raw)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return False
        self.customer = self.haggle = None
        return True

    @property
    def rent(self) -> int:
        return nice(12 * 1.07 ** (self.shop.day - 1))

    def market(self, item: Item) -> int:
        mult = D.NEWS[self.shop.news][1].get(item.category, 1)
        return max(1, round(D.ITEMS[item.key][2] * D.QUALITY[item.quality] * mult))

    def _item(self, key, quality=None, cost=0, stolen=False) -> Item:
        s = self.shop
        quality = quality or self.rng.choices(list(D.QUALITY), [3, 5, 2])[0]
        s.next_uid += 1
        return Item(s.next_uid - 1, key, quality, cost, stolen)

    def _fill_cart(self):
        """The morning cart: restock at close to market price, so haggling is always the better deal."""
        budget = max(30, self.shop.gold * .8)
        keys = [k for k, v in D.ITEMS.items() if v[2] * .95 <= budget]
        keys = keys[-14:]
        self.shop.cart = []
        for key in self.rng.sample(keys, min(4, len(keys))):
            item = self._item(key, "sound")
            item.cost = max(1, round(self.market(item) * self.rng.uniform(.86, .98)))
            self.shop.cart.append(item)

    def buy_cart(self, uid: int) -> bool:
        s = self.shop
        item = next((i for i in s.cart if i.uid == uid), None)
        if s.phase != "morning" or not item or s.gold < item.cost or len(s.stock) >= SHELF:
            return False
        s.gold -= item.cost
        s.cart.remove(item)
        s.stock.append(item)
        self.save()
        return True

    def open_shop(self) -> bool:
        if self.shop.phase != "morning":
            return False
        self.shop.phase, self.shop.served, self.shop.profit_today = "open", 0, 0
        self.save()
        return True

    # ---- customers -------------------------------------------------------
    def eligible(self):
        return [r for r in D.RANKS if r["rep"] <= self.shop.reputation and r["faction"] in D.ROLES]

    def _pick_rank(self):
        ranks = self.eligible()
        # Better clientele crowd out the small fry as the shop's name grows.
        weights = [r["weight"] * (1 + r["rep"] / 22) for r in ranks]
        return self.rng.choices(ranks, weights)[0]

    def next_customer(self) -> bool:
        s, rng = self.shop, self.rng
        if s.phase != "open" or self.haggle or s.served >= CUSTOMERS_PER_DAY:
            return False
        for _ in range(60):
            rank = self._pick_rank()
            low, high = rank["purse"]
            purse = min(high, max(low, nice(rng.uniform(low, high))))
            n = len(s.stock)
            sells = rng.random() < (1 if n == 0 else 0 if n >= SHELF else .7 if n < 4 else .4)
            if sells:
                low, high = rank["purse"][0] * .12, purse * 1.2
                keys = [k for k, v in D.ITEMS.items() if v[1] in rank["likes"] and low <= v[2] <= high
                        and v[2] * .7 <= max(s.gold, 8)]
                if not keys:
                    continue
                stolen = rank["id"] in ("peasant", "towns", "bronze", "soldier") and rng.random() < .16
                item = self._item(rng.choice(keys), stolen=stolen)
            elif rng.random() < MISSING_CHANCE:
                have = {i.key for i in s.stock}
                keys = [k for k, v in D.ITEMS.items() if k not in have and v[1] in rank["likes"] and purse * .1 <= v[2] <= purse]
                if not keys:
                    continue
                self._seat(rank, purse, "buy", self._item(rng.choice(keys), "sound"))
                self.haggle.missing = True
                return True
            else:
                fits = [i for i in s.stock if i.category in rank["likes"] and self.market(i) * .8 <= purse]
                if not fits:
                    continue
                item = rng.choices(fits, [self.market(i) for i in fits])[0]
            self._seat(rank, purse, "sell" if sells else "buy", item)
            return True
        # Nobody matched the stock: a cheap seller always turns up, so the day never stalls.
        self._seat(D.RANK["towns"], 80, "sell" if len(s.stock) < SHELF else "buy",
                   self._item("bread") if len(s.stock) < SHELF else min(s.stock, key=self.market))
        return True

    def _seat(self, rank, purse, side, item):
        rng = self.rng
        gender = rng.choice("fm")
        race = rng.choices(list(D.RACES), [8, 4, 4, 3, 0 if rank["faction"] == "noble" else 2])[0]
        motives = (D.MOTIVES_BUY if side == "buy" else D.MOTIVES_SELL)[rank["faction"]]
        motive, urgency = (D.STOLEN_STORY, .9) if item.stolen else rng.choice(motives)
        nature = rng.choice(D.PERSONALITIES)
        name = f"{rng.choice(D.FIRST[gender])} {rng.choice(D.LAST)}"
        if rank["faction"] == "noble":
            name = ("Lady " if gender == "f" else "Lord ") + name
        elif rank["id"] == "captain":
            name = "Captain " + name
        accent = accents.pick(rng, race, rank["faction"])
        self.customer = Customer(
            name, gender, race, rank["id"], nature["id"], side, motive, urgency, purse,
            round(rng.uniform(.35, 1), 2), rng.choice(accents.ACCENTS[accent][gender]), accent, rng.randrange(1 << 30),
            rng.choice(D.RACES[race][0]), rng.choice(D.HAIR))
        self.haggle = self._appraise(item, nature["patience"] + rng.randint(-1, 1))

    def _appraise(self, item: Item, patience: int) -> Haggle:
        """Work out what this customer secretly thinks the item is worth."""
        c, rng = self.customer, self.rng
        value = self.market(item)
        n = c.nature
        believed = value * (1 + rng.uniform(-.3, .3) * (1 - c.knowledge))
        if c.side == "buy":
            keen = 1.12 + .33 * c.urgency + (.12 if c.info["faction"] == "noble" else 0) + rng.uniform(-.05, .08)
            limit = min(believed * keen, c.purse)
            offer = min(believed * (.92 - n["greed"]), limit * .9)
        else:
            limit = believed * (.86 - .32 * c.urgency + rng.uniform(-.05, .05))
            offer = max(believed * (1.05 + n["greed"]), limit * 1.1)
        return Haggle(item, value, limit, nice(offer), patience, patience)

    def show(self, uid: int) -> Beat | None:
        """The player puts another item from the shelf in front of a buyer."""
        h, c = self.haggle, self.customer
        item = next((i for i in self.shop.stock if i.uid == uid), None)
        if not h or not item or c.side != "buy" or item.uid == h.item.uid:
            return None
        if not h.missing:            # offering an alternative to something out of stock is only helpful
            h.patience -= 1
        if h.patience <= 0:
            return self._leave("You are fed up with being shown things. Leave, annoyed.", offended=True)
        old = h
        fresh = self._appraise(item, old.max_patience)
        if item.category not in c.info["likes"]:
            fresh.limit *= .6
            fresh.offer = nice(fresh.offer * .55)
        fresh.patience, fresh.mood, fresh.rounds = old.patience, old.mood, old.rounds
        fresh.questions = old.questions
        self.haggle = fresh
        return Beat("offer", f"The shopkeeper shows you a different item instead: {item.label}. React to it in "
                    f"character and offer exactly {fresh.offer} gold for it.", fresh.offer)

    def spoken_offer(self, text: str) -> Item | None:
        """The shelf item the player just offered by name, if any ("I've no sword, but this dagger...")."""
        words = re.findall(r"[a-z']+", text.lower())
        best, score = None, 0
        for item in self.shop.stock:
            names = set(D.SPOKEN[D.ITEMS[item.key][3]].split())
            hits = [n for n, w in enumerate(words) if w in names or w.rstrip("s") in names]
            hits = [n for n in hits if not {"no", "not", "don't", "haven't", "without", "never", "any"} & set(words[max(0, n - 4):n])
                    or "but" in words[max(0, n - 4):n]]
            if hits:
                points = 1 + len(set(words) & set(item.label.lower().replace("'", "").split()))
                if points > score:
                    best, score = item, points
        return best

    # ---- haggling --------------------------------------------------------
    def opening(self) -> Beat:
        h, c = self.haggle, self.customer
        if h.missing:
            return Beat("missing", f"You just walked in. Greet the shopkeeper and ask whether they have a {h.item.label}. "
                        "Do not mention any price.")
        if c.side == "buy":
            d = f"You just walked in. Greet the shopkeeper, say you want the {h.item.label}, and offer exactly {h.offer} gold."
        else:
            d = f"You just walked in. Greet the shopkeeper, show them your {h.item.label}, and ask exactly {h.offer} gold for it."
        return Beat("offer", d, h.offer)

    def react(self, j: Judgement) -> Beat:
        h, c = self.haggle, self.customer
        s = 1 if c.side == "buy" else -1      # +1: customer wants a low price. -1: a high one.
        pays = "pay" if s > 0 else "take"

        if j.tone == "rude":
            h.mood -= 2
            h.patience -= 2
        elif j.tone == "friendly":
            h.mood = min(5, h.mood + 1)
        gained = 0.0
        if j.argument > 0 and j.tone != "rude":
            gained = min(.035 * j.argument / (1 + h.persuaded * 6), .24 - h.persuaded)
            h.persuaded += gained
            h.limit += s * h.value * gained
            if s > 0:
                h.limit = min(h.limit, c.purse)
            if j.argument >= 2:
                h.mood = min(5, h.mood + 1)
        if h.patience <= 0:
            return self._leave("You have been insulted. Say so sharply and storm out.", offended=True)
        if j.intent == "goodbye":
            return self._leave("The shopkeeper ended the talk. Say a short goodbye and leave.")

        if h.missing:
            h.questions += 1
            if h.questions > 1:
                h.patience -= 1
            if h.questions > 4 or h.patience <= 0:
                return self._leave(f"They have no {h.item.label} and you have waited long enough. Say you will try elsewhere, and leave.")
            if j.intent == "question":
                return Beat("missing", f"Answer the shopkeeper's question in character. You are still hoping they have a {h.item.label}. "
                            "Do not mention any price.")
            return Beat("missing", f"There is no {h.item.label} on the shelves. Answer the shopkeeper in character. If they say they "
                        "don't have it, show disappointment and ask whether they have something else that would do. Do not mention any price.")

        if j.intent == "accept" and j.price is None:
            return self._agree(h.agreed or h.offer)

        if j.price is not None:
            h.asked = j.price
            if h.agreed is not None:
                if s * (j.price - h.agreed) <= 0:
                    return self._agree(j.price)
                h.agreed = None
                h.patience -= 1
                h.mood -= 1
            return self._answer_price(j.price, s, pays, gained)

        if h.agreed is not None:
            return Beat("chat", f"You already agreed on {h.agreed} gold. Answer briefly and say you are ready "
                        "to shake hands on it.", h.agreed)

        if j.intent == "refuse" or gained:
            return self._nudge(s, pays, gained, refused=j.intent == "refuse")

        h.questions += 1
        if h.questions > 3:
            h.patience -= 1
            if h.patience <= 0:
                return self._leave("You ran out of time for chatter. Excuse yourself and leave.")
        tone = "Be a little warmer than before. " if h.mood > 1 else "You are irritated. " if h.mood < 0 else ""
        extra = " Hint that you cannot stay much longer." if h.patience <= 2 else ""
        return Beat("chat", f"Answer what the shopkeeper just said, in character. {tone}Do not name any new price; "
                    f"your price is still {h.offer} gold.{extra}", h.offer)

    def _answer_price(self, price, s, pays, gained) -> Beat:
        h = self.haggle
        h.rounds += 1
        if s * (price - h.offer) <= 0:                   # better than they hoped for
            return self._agree(price)
        too_much = price / max(h.limit, 1)
        if s > 0 and too_much > STORM_AT and price - h.limit >= 8 \
                and self.rng.random() < .2 + .8 * (too_much - STORM_AT) / (3 - STORM_AT):
            h.mood = -4
            return self._leave(f"The shopkeeper wants {price} gold, wildly more than you could ever pay. Lose your temper in "
                               "frustration, tell them how absurd it is, and storm out.", offended=True)
        if h.rounds > 1:
            h.patience -= 1
        over = s * (price - h.limit) / h.value           # >0: beyond what they can stomach
        if over > .5:
            h.mood -= 1
            h.patience -= 1
        if h.patience <= 0:
            return self._leave(f"{price} gold is no good to you and you are out of patience. Refuse and walk out.",
                               offended=over > .5)
        moved = self._concede(price, s, self.customer.nature["give"] + gained * 3)
        gap = s * (price - h.offer) / h.value
        if over <= 0 and gap <= .05 + .03 * h.rounds + gained:
            return self._agree(price)
        if h.patience == 1:
            return Beat("final", f"{price} gold is not acceptable. Say firmly that {h.offer} gold is your final offer.", h.offer)
        if over > .5:
            return Beat("shock", f"{price} gold is outrageous! React with shock. You will {pays} {h.offer} gold.", h.offer)
        if moved:
            return Beat("counter", f"Turn down {price} gold and counter with exactly {h.offer} gold.", h.offer)
        return Beat("hold", f"Turn down {price} gold. You cannot go beyond {h.offer} gold; say so.", h.offer)

    def _nudge(self, s, pays, gained, refused) -> Beat:
        h = self.haggle
        if refused:
            h.rounds += 1
            if not gained:
                h.patience -= 1
            if h.patience <= 0:
                return self._leave("The haggling is going nowhere. Give up politely and leave.")
        moved = self._concede(h.limit, s, .12 + gained * 5) if gained or h.rounds < 3 else False
        if moved:
            why = "The shopkeeper made a point that moved you. " if gained else "You still want this deal. "
            return Beat("counter", f"{why}Respond to it and improve your price: you will {pays} exactly {h.offer} gold.", h.offer)
        return Beat("hold", f"Respond in character, but your price stays at {h.offer} gold.", h.offer)

    def _concede(self, target, s, rate) -> bool:
        """Move the standing offer towards target, never past it or past the hidden limit."""
        h = self.haggle
        goal = min(target, h.limit) if s > 0 else max(target, h.limit)
        if s * (goal - h.offer) <= 0:
            return False
        step = nice(h.offer + (goal - h.offer) * min(rate, .9))
        if step == h.offer:
            step += s
        step = min(step, math.floor(goal)) if s > 0 else max(step, math.ceil(goal))
        if s * (step - h.offer) <= 0:
            return False
        h.offer = step
        return True

    def _agree(self, price) -> Beat:
        h = self.haggle
        h.agreed = h.offer = price
        return Beat("agree", f"Agree to the deal at exactly {price} gold and offer to shake on it.", price)

    def _leave(self, direction, offended=False) -> Beat:
        self.haggle.offended = offended
        return Beat("leave", direction, over=True)

    def can_close(self) -> str | None:
        """Why the deal on the table can't be closed, or None when it can."""
        h, s = self.haggle, self.shop
        if not h:
            return "Nobody is at the counter."
        if h.missing:
            return f"You have no {h.item.label} to sell."
        price = h.agreed or h.offer
        if self.customer.side == "sell":
            if s.gold < price:
                return "You don't have enough gold."
            if len(s.stock) >= SHELF:
                return "Your shelves are full."
        return None

    def close_deal(self) -> dict:
        """Shake hands at the agreed price, or at the customer's standing offer."""
        h, s, c = self.haggle, self.shop, self.customer
        assert self.can_close() is None
        price = h.agreed or h.offer
        ratio = price / h.value
        if c.side == "buy":
            s.stock = [i for i in s.stock if i.uid != h.item.uid]
            s.gold += price
            profit = price - h.item.cost
            s.profit_today += profit
            s.profit_total += profit
            rep = 3 if ratio <= 1 else 2 if ratio <= 1.15 else .5 if ratio <= 1.3 else -2.5
        else:
            s.gold -= price
            h.item.cost = price
            s.stock.append(h.item)
            profit = None
            rep = 2.5 if ratio >= .85 else 1.5 if ratio >= .6 else 0 if ratio >= .45 else -2
            if h.item.stolen:
                s.hot_goods.append(h.item.uid)
        rep += max(-1, min(1, h.mood * .4))
        self._repute(rep)
        s.deals += 1
        out = dict(kind="deal", side=c.side, price=price, profit=profit, item=h.item.label, value=h.value)
        self._done()
        return out

    def walk_out(self, dismissed=False) -> dict:
        h, name = self.haggle, self.customer.name
        self._repute(-3 if h.offended else 0 if h.missing else -1 if dismissed else -.3)
        out = dict(kind="left", offended=h.offended, name=name)
        self._done()
        return out

    def _done(self):
        self.customer = self.haggle = None
        self.shop.served += 1
        self.save()

    def _repute(self, delta):
        r = self.shop.reputation
        if delta > 0:
            delta *= .62 * (1 - r / 130)     # a great name grows slowly
        self.shop.reputation = max(0.0, min(100.0, r + delta))

    # ---- end of day ------------------------------------------------------
    @property
    def day_over(self): return self.shop.phase == "open" and not self.haggle and self.shop.served >= CUSTOMERS_PER_DAY

    def end_day(self) -> dict:
        s, rng = self.shop, self.rng
        notes = []
        for uid in s.hot_goods:
            if rng.random() < .55:
                item = next((i for i in s.stock if i.uid == uid), None)
                if item:
                    s.stock.remove(item)
                    notes.append(f"The town watch seized your {item.label}. It was stolen!")
                    self._repute(-5)
                else:
                    notes.append("The watch traced stolen goods to your counter. People talk.")
                    self._repute(-3)
        s.hot_goods = []
        rent, paid = self.rent, True
        if s.gold >= rent:
            s.gold -= rent
            s.missed_rent = 0
        else:
            paid = False
            s.missed_rent += 1
            notes.append("You couldn't make rent. The landlord allows one more night, no longer."
                         if s.missed_rent < 2 else "The landlord has changed the locks.")
        for r in self.eligible():
            if r["id"] not in s.known:
                s.known.append(r["id"])
                notes.append(D.WHISPERS.get(r["id"], ""))
        s.report = dict(day=s.day, profit=s.profit_today, rent=rent, paid=paid, notes=[n for n in notes if n])
        if s.missed_rent >= 2:
            s.phase = "bankrupt"
        else:
            s.phase = "morning"
            s.day += 1
            s.served = 0
            s.news = rng.choice([i for i in range(len(D.NEWS)) if i != s.news])
            self._fill_cart()
        self.save()
        return s.report

    # ---- what the player may see ----------------------------------------
    def _item_view(self, i: Item):
        name, cat, _, icon, colour = D.ITEMS[i.key]
        return dict(uid=i.uid, name=i.label, category=cat, quality=i.quality, icon=icon, colour=colour,
                    cost=i.cost, value=self.market(i))

    def view(self) -> dict:
        """Client state. Reputation, limits, purses, motives and stolen goods never leave the server."""
        s, h, c = self.shop, self.haggle, self.customer
        v = dict(gold=s.gold, day=s.day, phase=s.phase, served=s.served, per_day=CUSTOMERS_PER_DAY, shelf=SHELF,
                 rent=self.rent, news=D.NEWS[s.news][0], profit_today=s.profit_today, profit_total=s.profit_total,
                 deals=s.deals, stock=[self._item_view(i) for i in s.stock], cart=[self._item_view(i) for i in s.cart],
                 report=s.report, customer=None)
        if h:
            item = self._item_view(h.item)
            if c.side == "sell":
                item["cost"] = None
            v["customer"] = dict(
                name=c.name, title=c.info["title"], home=accents.ACCENTS[c.accent]["home"], missing=h.missing, faction=c.info["faction"], look=c.info["look"], race=c.race,
                gender=c.gender, seed=c.look_seed, skin=c.skin, hair=c.hair, side=c.side, item=item,
                offer=None if h.missing else h.offer, asked=h.asked, agreed=h.agreed, patience=max(0, h.patience),
                max_patience=h.max_patience, mood=h.mood, pitch=D.RACES[c.race][1], blocked=self.can_close())
        return v
