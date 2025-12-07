from __future__ import annotations
import random
import sys
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple, Callable

# Data model

@dataclass
class Item:
    name: str
    description: str = ""
    item_type: str = "misc"   # weapon, armor, potion, quest, misc
    value: int = 0            # damage/defense/heal
    price: int = 0

    def __post_init__(self) -> None:
        self.name = self.name.title()
        self.item_type = self.item_type.lower()

    def short(self) -> str:
        if self.item_type == "weapon":
            return f"{self.name} (W:{self.value})"
        if self.item_type == "armor":
            return f"{self.name} (A:{self.value})"
        if self.item_type == "potion":
            return f"{self.name} (Heal:{self.value})"
        if self.item_type == "quest":
            return f"{self.name} (Quest Item)"
        return self.name

    def long(self) -> str:
        s = f"{self.name}: {self.description}"
        if self.item_type == "weapon":
            s += f"\n  Damage: {self.value}"
        elif self.item_type == "armor":
            s += f"\n  Defense: {self.value}"
        elif self.item_type == "potion":
            s += f"\n  Heals: {self.value} HP"
        if self.price:
            s += f"\n  Price: {self.price} gold"
        return s


@dataclass
class Drop:
    item: Optional[Item]
    chance: float
    min_gold: int = 0
    max_gold: int = 0


@dataclass
class Enemy:
    name: str
    max_hp: int
    attack: int
    defense: int
    xp: int
    description: str = ""
    loot: List[Drop] = field(default_factory=list)

    hp: int = field(init=False)
    stunned: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        self.name = self.name.title()
        self.hp = self.max_hp

    def is_alive(self) -> bool:
        return self.hp > 0

    def summary(self) -> str:
        return f"{self.name} (HP:{self.hp}/{self.max_hp} ATK:{self.attack} DEF:{self.defense})"


@dataclass
class NPC:
    name: str
    role: str                    # shop, quest, healer, misc
    dialog: List[str] = field(default_factory=list)
    shop_inventory: List[Item] = field(default_factory=list)

    def speak(self) -> None:
        if not self.dialog:
            print(f"{self.name} says nothing.")
            return
        for line in self.dialog:
            print(f"{self.name}: {line}")


@dataclass
class Quest:
    id: str
    title: str
    description: str
    steps: List[str]
    rewards: List[Item] = field(default_factory=list)
    gold_reward: int = 0

    current_step: int = 0
    is_active: bool = False
    is_complete: bool = False

    def progress(self) -> None:
        if not self.is_active or self.is_complete:
            return
        self.current_step += 1
        if self.current_step >= len(self.steps):
            self.is_complete = True

    def goal(self) -> str:
        if self.is_complete:
            return "Quest complete."
        return self.steps[self.current_step]


# Player

class Player:
    def __init__(self) -> None:
        self.name: Optional[str] = None
        self.char_class: Optional[str] = None

        self.x = 0
        self.y = 0

        self.level = 1
        self.xp = 0
        self.xp_to_next = 100

        self.max_hp = 100
        self.hp = 100
        self.strength = 10
        self.dexterity = 10

        self.inventory: List[Item] = []
        self.equipped_weapon: Optional[Item] = None
        self.equipped_armor: Optional[Item] = None

        self.gold = 0
        self.quests: Dict[str, Quest] = {}

        self.ability_used = False

    def display_status(self) -> None:
        print("\n--- PLAYER STATUS ---")
        print(f"Name : {self.name or 'UNNAMED'}  Class: {self.char_class or 'None'}")
        print(f"Level: {self.level}  XP: {self.xp}/{self.xp_to_next}")
        print(f"HP   : {self.hp}/{self.max_hp}  STR: {self.strength}  DEX: {self.dexterity}")
        print(f"Gold : {self.gold}")
        print(f"Weapon: {(self.equipped_weapon.name if self.equipped_weapon else 'None')}")
        print(f"Armor : {(self.equipped_armor.name if self.equipped_armor else 'None')}")
        inv = ", ".join(it.short() for it in self.inventory) or "(empty)"
        print(f"Inventory: {inv}")
        print("----------------------\n")

    def create_character(self) -> None:
        print("Create your character.")
        while not self.name:
            n = input("Name: ").strip()
            if n:
                self.name = n
        print("Choose class: 1) Warrior 2) Hunter 3) Mage")
        while not self.char_class:
            c = input("Enter 1/2/3: ").strip()
            if c == "1":
                self.char_class = "Warrior"
                self.max_hp = 120
                self.hp = 120
                self.strength = 15
                self.dexterity = 8
            elif c == "2":
                self.char_class = "Hunter"
                self.max_hp = 90
                self.hp = 90
                self.strength = 11
                self.dexterity = 14
            elif c == "3":
                self.char_class = "Mage"
                self.max_hp = 80
                self.hp = 80
                self.strength = 8
                self.dexterity = 13
            else:
                print("Invalid choice.")
        print(f"Welcome, {self.name} the {self.char_class}!\n")

    def show_inventory(self) -> None:
        print("\n--- INVENTORY ---")
        if not self.inventory:
            print("(empty)")
        else:
            for i, it in enumerate(self.inventory, 1):
                print(f"{i}. {it.short()} - {it.description}")
        print("-----------------\n")

    def find_item(self, prefix: str) -> Optional[Item]:
        p = prefix.lower()
        for it in self.inventory:
            if it.name.lower().startswith(p):
                return it
        return None

    def take_item(self, room: "Room", name: str) -> bool:
        pref = name.lower()
        for it in list(room.items):
            if it.name.lower().startswith(pref):
                self.inventory.append(it)
                room.items.remove(it)
                print(f"You picked up: {it.name}.")
                return True
        print("No such item here.")
        return False

    def drop_item(self, room: "Room", name: str) -> bool:
        it = self.find_item(name)
        if not it:
            print("You don't have that item.")
            return False
        self.inventory.remove(it)
        room.items.append(it)
        print(f"You dropped: {it.name}.")
        if self.equipped_weapon == it:
            self.equipped_weapon = None
            print("You unequipped that weapon.")
        if self.equipped_armor == it:
            self.equipped_armor = None
            print("You unequipped that armor.")
        return True

    def use_item(self, name: str) -> bool:
        it = self.find_item(name)
        if not it:
            print("You don't have that item.")
            return False
        if it.item_type == "potion":
            heal = it.value
            old = self.hp
            self.hp = min(self.max_hp, self.hp + heal)
            self.inventory.remove(it)
            print(f"You drank {it.name} and recovered {self.hp - old} HP.")
            return True
        if it.item_type in ("weapon", "armor"):
            print("To equip, use: EQUIP <name>")
            return False
        if it.item_type == "quest":
            print("This is a quest item.")
            return False
        print(f"You use {it.name}.")
        return True

    def equip_item(self, name: str) -> bool:
        it = self.find_item(name)
        if not it:
            print("You don't have that item.")
            return False
        if it.item_type == "weapon":
            self.equipped_weapon = it
            print(f"You equipped {it.name} as your weapon.")
            return True
        if it.item_type == "armor":
            self.equipped_armor = it
            print(f"You equipped {it.name} as your armor.")
            return True
        print("Cannot equip that item.")
        return False

    def unequip(self, which: str) -> None:
        w = which.lower()
        if w == "weapon":
            if self.equipped_weapon:
                print(f"You unequipped {self.equipped_weapon.name}.")
                self.equipped_weapon = None
            else:
                print("No weapon equipped.")
        elif w == "armor":
            if self.equipped_armor:
                print(f"You unequipped {self.equipped_armor.name}.")
                self.equipped_armor = None
            else:
                print("No armor equipped.")
        else:
            print("Specify UNEQUIP WEAPON or UNEQUIP ARMOR.")

    def attack_damage(self) -> int:
        weapon = self.equipped_weapon.value if self.equipped_weapon else 0
        return self.strength + weapon + random.randint(1, 6)

    def use_ability(self, enemy: Enemy) -> bool:
        if self.ability_used:
            print("Ability already used this combat.")
            return False
        if not self.char_class:
            print("No class.")
            return False
        print(f"{self.name} uses {self.char_class} ability!")
        if self.char_class == "Warrior":
            base = self.strength + (self.equipped_weapon.value if self.equipped_weapon else 5)
            dmg = int(base * 1.5)
            enemy.hp -= dmg
            enemy.stunned = True
            print(f"Shield Bash does {dmg} damage and stuns.")
        elif self.char_class == "Ranger":
            total = 0
            for _ in range(2):
                d = (self.attack_damage() // 2)
                enemy.hp -= d
                total += d
            print(f"Rapid Shot deals {total} total damage.")
        elif self.char_class == "Mage":
            dmg = 35 + self.dexterity
            enemy.hp -= dmg
            print(f"Fireball deals {dmg} damage.")
        else:
            print("Unknown class ability.")
            return False
        self.ability_used = True
        return True

    def add_xp(self, amount: int) -> None:
        self.xp += amount
        print(f"Gained {amount} XP.")
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level_up()

    def level_up(self) -> None:
        self.level += 1
        self.max_hp += 10
        self.hp = self.max_hp
        self.strength += 2
        self.dexterity += 1
        self.xp_to_next = int(self.xp_to_next * 1.4)
        print(f"*** Level up! Now level {self.level}. ***")


# Room

@dataclass
class Room:
    name: str
    description: str
    x: int
    y: int
    items: List[Item] = field(default_factory=list)
    enemy: Optional[Enemy] = None
    npcs: List[NPC] = field(default_factory=list)
    visited: bool = False

    def display(self) -> None:
        print("\n" + "=" * 50)
        print(f"Location: {self.name} ({self.x},{self.y})")
        if not self.visited:
            print(self.description)
            self.visited = True
        if self.npcs:
            print("People here:")
            for n in self.npcs:
                print(f" - {n.name} ({n.role})")
        if self.items:
            print("Items here:")
            for it in self.items:
                print(f" - {it.short()}")
        if self.enemy and self.enemy.is_alive():
            print("Hostile:", self.enemy.summary())
        else:
            print("No enemies here.")
        print("=" * 50)


# Shop
class Shop:
    def __init__(self, owner: NPC) -> None:
        self.owner = owner

    def open_shop(self, player: Player) -> None:
        print(f"\n{self.owner.name}'s shop.")
        while True:
            print(f"\nYour gold: {player.gold}")
            print("Shop inventory:")
            for i, it in enumerate(self.owner.shop_inventory, 1):
                print(f"{i}. {it.name} - {it.price}g ({it.short()})")
            print("Commands: BUY <num> | SELL <item name> | EXIT")
            cmd = input("> ").strip()
            if not cmd:
                continue
            parts = cmd.split(maxsplit=1)
            action = parts[0].upper()
            if action == "EXIT":
                print("Leaving shop.")
                return
            if action == "BUY" and len(parts) == 2:
                try:
                    idx = int(parts[1]) - 1
                except ValueError:
                    print("Use BUY <number>.")
                    continue
                if 0 <= idx < len(self.owner.shop_inventory):
                    item = self.owner.shop_inventory[idx]
                    if player.gold >= item.price:
                        player.gold -= item.price
                        player.inventory.append(item)
                        print(f"You bought {item.name}.")
                    else:
                        print("Not enough gold.")
                else:
                    print("Invalid item number.")
                continue
            if action == "SELL" and len(parts) == 2:
                name = parts[1]
                it = player.find_item(name)
                if not it:
                    print("You don't have that item.")
                    continue
                sell_price = max(1, it.price // 2) if it.price else 1
                player.gold += sell_price
                player.inventory.remove(it)
                print(f"You sold {it.name} for {sell_price} gold.")
                continue
            print("Unknown shop command.")


# Factories

def create_items() -> Dict[str, Item]:
    items = {}
    items["shortsword"] = Item("Shortsword", "A balanced short sword.", "weapon", value=6, price=40)
    items["longsword"] = Item("Longsword", "A heavy blade.", "weapon", value=10, price=100)
    items["dagger"] = Item("Dagger", "A quick blade.", "weapon", value=4, price=25)
    items["fire_staff"] = Item("Fire Staff", "A staff humming with magic.", "weapon", value=12, price=140)
    items["leather_armor"] = Item("Leather Armor", "Light protection.", "armor", value=3, price=50)
    items["chainmail"] = Item("Chainmail", "Sturdy armor.", "armor", value=6, price=120)
    items["healing_potion"] = Item("Healing Potion", "Heals 30 HP.", "potion", value=30, price=35)
    items["greater_potion"] = Item("Greater Potion", "Heals 70 HP.", "potion", value=70, price=90)
    items["goblin_ear"] = Item("Goblin Ear", "Proof of goblin kills.", "quest", price=0)
    items["skeleton_key"] = Item("Skeleton Key", "Opens old locks.", "quest", price=0)
    items["mysterious_gem"] = Item("Mysterious Gem", "Shiny and odd.", "misc", price=200)
    return items


def create_enemies(items: Dict[str, Item]) -> List[Enemy]:
    enemies: List[Enemy] = []
    enemies.append(Enemy("Goblin", 40, 6, 1, xp=30,
                         description="Small and sneaky.",
                         loot=[Drop(items["goblin_ear"], 0.5, 0, 0), Drop(None, 0.8, 2, 10)]))
    enemies.append(Enemy("Wolf", 45, 8, 2, xp=35,
                         description="A hungry wolf.",
                         loot=[Drop(None, 1.0, 3, 12)]))
    enemies.append(Enemy("Skeleton", 60, 9, 3, xp=50,
                         description="Bones clatter.",
                         loot=[Drop(items["skeleton_key"], 0.1, 0, 0), Drop(None, 0.7, 5, 18)]))
    enemies.append(Enemy("Bandit", 70, 11, 4, xp=70,
                         description="A greedy bandit.",
                         loot=[Drop(items["dagger"], 0.15, 0, 0), Drop(None, 0.6, 8, 25)]))
    enemies.append(Enemy("Ogre", 120, 18, 6, xp=180,
                         description="Huge and brutal.",
                         loot=[Drop(items["mysterious_gem"], 0.05, 0, 0), Drop(None, 0.8, 20, 80)]))
    enemies.append(Enemy("Witch", 80, 14, 2, xp=120,
                         description="Wields dark magic.",
                         loot=[Drop(items["healing_potion"], 0.4, 0, 0), Drop(None, 0.6, 10, 40)]))
    return enemies


def create_npcs(items: Dict[str, Item]) -> Dict[str, NPC]:
    npcs: Dict[str, NPC] = {}
    shop = NPC("Martha", "shop", dialog=["Welcome! I buy and sell goods."],
               shop_inventory=[items["shortsword"], items["leather_armor"], items["healing_potion"], items["dagger"]])
    giver = NPC("Eldon", "quest", dialog=["If you help with the goblin problem, I'll reward you."])
    healer = NPC("Sister Amara", "healer", dialog=["I can heal you for a price."])
    npcs["martha"] = shop
    npcs["eldon"] = giver
    npcs["amara"] = healer
    return npcs


def create_quests(items: Dict[str, Item]) -> Dict[str, Quest]:
    quests: Dict[str, Quest] = {}
    q1 = Quest("q_retrieve_ear", "Goblin Trouble", "Collect 3 Goblin Ears for Eldon.",
               steps=["Talk to Eldon", "Bring back 3 Goblin Ears", "Return to Eldon"], rewards=[items["healing_potion"]], gold_reward=50)
    q2 = Quest("q_skeleton_key", "Locked Secrets", "Find a skeleton key in the ruins.",
               steps=["Find a Skeleton Key", "Bring it to Eldon"], rewards=[items["mysterious_gem"]], gold_reward=120)
    quests[q1.id] = q1
    quests[q2.id] = q2
    return quests


# Game engine

class Game:
    def __init__(self) -> None:
        self.items = create_items()
        self.enemies = create_enemies(self.items)
        self.npcs = create_npcs(self.items)
        self.quests = create_quests(self.items)
        self.rooms: Dict[Tuple[int, int], Room] = {}
        self.random_encounter_chance = 0.35
        self.min_x, self.max_x = 0, 3
        self.min_y, self.max_y = 0, 3

    def add_room(self, room: Room) -> None:
        self.rooms[(room.x, room.y)] = room

    def room_at(self, x: int, y: int) -> Optional[Room]:
        return self.rooms.get((x, y))

    def spawn_from_proto(self, proto: Enemy) -> Enemy:
        return Enemy(proto.name, proto.max_hp, proto.attack, proto.defense, proto.xp, proto.description, proto.loot[:])

    def random_encounter(self, room: Room) -> None:
        if random.random() < self.random_encounter_chance and not (room.enemy and room.enemy.is_alive()):
            proto = random.choice(self.enemies)
            room.enemy = self.spawn_from_proto(proto)
            print(f"\nA wild {room.enemy.name} appears!")

    def enter_room(self, player: Player) -> None:
        room = self.room_at(player.x, player.y)
        if not room:
            print("You wander into nothingness.")
            return
        room.display()
        if not (room.enemy and room.enemy.is_alive()):
            self.random_encounter(room)

    def handle_move(self, player: Player, dirc: str) -> None:
        dx = dy = 0
        if dirc == "W":
            dy = 1
        elif dirc == "S":
            dy = -1
        elif dirc == "A":
            dx = -1
        elif dirc == "D":
            dx = 1
        nx, ny = player.x + dx, player.y + dy
        if self.min_x <= nx <= self.max_x and self.min_y <= ny <= self.max_y:
            player.x, player.y = nx, ny
        else:
            print("You cannot go that way.")

    def prompt(self, player: Player) -> None:
        print("\nCommands: W/A/S/D | TALK <name> | SHOP | QUESTS | INVENTORY | STATUS | TAKE <item> | DROP <item> | EQUIP <name> | UNEQUIP <weapon/armor> | EXAMINE <item> | COMBAT | Q")
        cmd = input("> ").strip()
        if not cmd:
            return
        parts = cmd.split(maxsplit=1)
        verb = parts[0].upper()

        if verb in ("Q", "QUIT"):
            print("Farewell.")
            sys.exit(0)
        if verb in ("W", "A", "S", "D") and len(parts) == 1:
            self.handle_move(player, verb)
            return
        if verb in ("INVENTORY", "I"):
            player.show_inventory()
            return
        if verb == "STATUS":
            player.display_status()
            return
        if verb == "TALK" and len(parts) == 2:
            self.talk(player, parts[1])
            return
        if verb == "SHOP":
            room = self.room_at(player.x, player.y)
            if not room:
                print("No shop here.")
                return
            shop_npc = next((n for n in room.npcs if n.role == "shop"), None)
            if shop_npc:
                Shop(shop_npc).open_shop(player)
            else:
                print("No shopkeeper here.")
            return
        if verb == "TAKE" and len(parts) == 2:
            room = self.room_at(player.x, player.y)
            if room:
                player.take_item(room, parts[1])
            else:
                print("No room here.")
            return
        if verb == "DROP" and len(parts) == 2:
            room = self.room_at(player.x, player.y)
            if room:
                player.drop_item(room, parts[1])
            else:
                print("No room here.")
            return
        if verb == "EQUIP" and len(parts) == 2:
            player.equip_item(parts[1])
            return
        if verb == "UNEQUIP" and len(parts) == 2:
            player.unequip(parts[1])
            return
        if verb == "EXAMINE" and len(parts) == 2:
            self.examine(player, parts[1])
            return
        if verb == "COMBAT":
            room = self.room_at(player.x, player.y)
            if room and room.enemy and room.enemy.is_alive():
                self.start_combat(player, room.enemy, room)
            else:
                print("No enemy here.")
            return
        if verb == "QUESTS":
            self.show_quests(player)
            return

        print("Unknown command.")

    def examine(self, player: Player, name: str) -> None:
        n = name.lower()
        for it in player.inventory:
            if it.name.lower().startswith(n):
                print(it.long())
                return
        room = self.room_at(player.x, player.y)
        if room:
            for it in room.items:
                if it.name.lower().startswith(n):
                    print(it.long())
                    return
            for npc in room.npcs:
                if npc.name.lower().startswith(n):
                    npc.speak()
                    return
            if room.enemy and room.enemy.name.lower().startswith(n):
                print(room.enemy.summary())
                return
        print("You don't see that here.")

    def talk(self, player: Player, name: str) -> None:
        room = self.room_at(player.x, player.y)
        if not room:
            print("No one here.")
            return
        target = None
        for npc in room.npcs:
            if npc.name.lower().startswith(name.lower()):
                target = npc
                break
        if not target:
            print("No such person here.")
            return
        target.speak()
        if target.role == "shop":
            Shop(target).open_shop(player)
        elif target.role == "quest":
            self.offer_quests(player, target)
        elif target.role == "healer":
            self.heal_service(player, target)

    def heal_service(self, player: Player, npc: NPC) -> None:
        print(f"{npc.name}: I can heal you for 20 gold. Proceed? (yes/no)")
        ans = input("> ").strip().lower()
        if ans in ("y", "yes"):
            if player.gold >= 20:
                player.gold -= 20
                player.hp = player.max_hp
                print("You are fully healed.")
            else:
                print("Not enough gold.")

    def offer_quests(self, player: Player, npc: NPC) -> None:
        print(f"{npc.name}: I have tasks if you're willing.")
        for qid, q in self.quests.items():
            status = "Active" if q.is_active else ("Complete" if q.is_complete else "Available")
            print(f"- {qid}: {q.title} [{status}]")
        print("To accept: TAKE <quest_id>")
        cmd = input("> ").strip().split(maxsplit=1)
        if not cmd:
            return
        if cmd[0].upper() == "TAKE" and len(cmd) == 2:
            qname = cmd[1].strip().lower()
            for qid, q in self.quests.items():
                if qid.lower().startswith(qname) or q.title.lower().startswith(qname):
                    if q.is_active:
                        print("You already accepted that quest.")
                        return
                    if q.is_complete:
                        print("Quest already complete.")
                        return
                    q.is_active = True
                    player.quests[qid] = q
                    print(f"Quest accepted: {q.title}")
                    return
            print("No matching quest found.")

    def show_quests(self, player: Player) -> None:
        if not player.quests:
            print("No active quests.")
            return
        for q in player.quests.values():
            print(f"{q.title}: {q.description}")
            print(f"  Step {q.current_step+1}/{len(q.steps)}: {q.goal()}")
            print(f"  Rewards: {q.gold_reward} gold and {[it.name for it in q.rewards]}")

    def start_combat(self, player: Player, enemy: Enemy, room: Room) -> None:
        print(f"\n=== Combat: {player.name} vs {enemy.name} ===")
        player.ability_used = False
        enemy.stunned = False
        while player.hp > 0 and enemy.is_alive():
            print("\n" + "-" * 40)
            print(enemy.summary())
            print(f"You: HP {player.hp}/{player.max_hp}  Gold: {player.gold}")
            print("Actions: 1) Attack  2) Ability  3) Item  4) Flee")
            choice = input("> ").strip()
            if choice == "1":
                dmg = player.attack_damage()
                net = max(0, dmg - enemy.defense)
                enemy.hp -= net
                print(f"You attack for {dmg} -> net {net}.")
            elif choice == "2":
                player.use_ability(enemy)
            elif choice == "3":
                player.show_inventory()
                iname = input("Use which item (name or blank): ").strip()
                if iname:
                    player.use_item(iname)
            elif choice == "4":
                if random.random() < (player.dexterity / 40):
                    print("You fled.")
                    return
                else:
                    print("Failed to flee.")
            else:
                print("Invalid choice.")
                continue

            if not enemy.is_alive():
                print(f"\nYou defeated {enemy.name}!")
                self.handle_defeat(player, enemy, room)
                return

            # enemy turn
            if enemy.stunned:
                print(f"{enemy.name} is stunned this turn.")
                enemy.stunned = False
            else:
                armor = player.equipped_armor.value if player.equipped_armor else 0
                edmg = max(0, enemy.attack - armor)
                if player.dexterity > random.randint(1, 20):
                    print("You partially dodge.")
                    edmg = max(0, edmg - player.dexterity // 2)
                player.hp -= edmg
                print(f"{enemy.name} hits you for {edmg}.")

            if player.hp <= 0:
                print("You died. Game over.")
                sys.exit(0)

    def handle_defeat(self, player: Player, enemy: Enemy, room: Room) -> None:
        player.add_xp(enemy.xp)
        gold_total = 0
        for d in enemy.loot:
            if random.random() < d.chance:
                if d.item:
                    room.items.append(d.item)
                    print(f"Enemy dropped {d.item.name}.")
                if d.max_gold > 0 or d.min_gold > 0:
                    gold = random.randint(d.min_gold, d.max_gold) if d.max_gold >= d.min_gold else d.min_gold
                    gold_total += gold
        if gold_total:
            player.gold += gold_total
            print(f"You loot {gold_total} gold.")
        self.auto_progress(player, enemy)
        room.enemy = None

    def auto_progress(self, player: Player, enemy: Enemy) -> None:
        # Example automation: goblin ear quest progression
        for q in list(player.quests.values()):
            if not q.is_active or q.is_complete:
                continue
            if q.id == "q_retrieve_ear":
                ears = sum(1 for it in player.inventory if it.name.lower() == "goblin ear")
                if ears >= 3 and not q.is_complete:
                    q.progress()
                    if q.is_complete:
                        player.gold += q.gold_reward
                        for it in q.rewards:
                            player.inventory.append(it)
                        print(f"Quest complete: {q.title}. You received {q.gold_reward} gold and rewards.")
            if q.id == "q_skeleton_key":
                keys = sum(1 for it in player.inventory if it.name.lower() == "skeleton key")
                if keys >= 1 and not q.is_complete:
                    q.progress()
                    if q.is_complete:
                        player.gold += q.gold_reward
                        for it in q.rewards:
                            player.inventory.append(it)
                        print(f"Quest complete: {q.title}. You received {q.gold_reward} gold and rewards.")

    def build_demo(self) -> Tuple[Player, List[Room]]:
        town = Room("Town Square", "A lively town center.", 0, 0)
        armory = Room("Armory", "Weapons and armor line the walls.", 1, 0)
        woods = Room("Whispering Woods", "Goblins lurk here.", 0, 1)
        ruins = Room("Ancient Ruins", "Home to skeletons.", 1, 1)
        cave = Room("Rocky Cave", "Deep and dark.", 2, 1)
        town.npcs.append(self.npcs["martha"])
        town.npcs.append(self.npcs["eldon"])
        armory.npcs.append(self.npcs["amara"])
        armory.items.append(self.items["shortsword"])
        armory.items.append(self.items["leather_armor"])
        woods.items.append(self.items["healing_potion"])
        ruins.items.append(self.items["skeleton_key"])
        woods.enemy = self.spawn_from_proto(self.enemies[0])   # goblin
        ruins.enemy = self.spawn_from_proto(self.enemies[2])   # skeleton
        cave.enemy = self.spawn_from_proto(self.enemies[4])    # ogre
        for r in (town, armory, woods, ruins, cave):
            self.add_room(r)
        player = Player()
        player.create_character()
        player.x, player.y = 0, 0
        player.gold = 20
        return player, [town, armory, woods, ruins, cave]


# Main
def main() -> None:
    game = Game()
    player, _rooms = game.build_demo()
    print("\nWelcome to the RPG Prototype. Use W/A/S/D to move. Type Q to quit.")
    while True:
        game.enter_room(player)
        game.prompt(player)


if __name__ == "__main__":
    main()
