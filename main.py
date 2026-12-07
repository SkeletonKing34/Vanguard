import pygame
import sys

# --- Pygame Initialization & Constants ---
pygame.init()
WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Vanguard")

bg_raw = pygame.image.load("bg.png")
bg = pygame.transform.scale(bg_raw, (WIDTH, HEIGHT))

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (200, 50, 50)
BRIGHT_RED = (245, 70, 70)
BLUE = (50, 100, 200)
GREEN = (100, 200, 100)
SOFT_GREEN = (170, 235, 170)
DARK_GREEN = (30, 130, 30)
GRAY = (160, 160, 160)
YELLOW = (245, 225, 110)
GOLD = (218, 165, 32)
PURPLE = (150, 50, 150)
TARGET_FILL = (255, 185, 150)
TARGET_GLOW = (255, 90, 40)

# Fonts (Aptos)
title_font = pygame.font.SysFont("aptos", 100, bold=True)
font = pygame.font.SysFont("aptos", 32)
small_font = pygame.font.SysFont("aptos", 20)
tiny_font = pygame.font.SysFont("aptos", 15)
huge_font = pygame.font.SysFont("aptos", 56, bold=True)

# --- Card Database ---
CARD_DATABASE = {
    "Knight": {
        "hp": 80,
        "passive": "Blockade: +5 Arm adj",
        "attack": "Shield Bash: 15 dmg, root",
        "signature": "Bastion: +20 Arm self/adj",
        "oath_desc": "Tank: Block 50 dmg",
        "oath_max":30,
        "needs_target": {"passive": True, "attack": True, "signature": False},
        "auto_passive": False,
    },
    "Archer": {
        "hp": 70,
        "passive": "Pierce: Ignore armour",
        "attack": "Shot: 20 dmg front/adj",
        "signature": "Poison Arrow: 20 dmg + Poison",
        "oath_desc": "Marksman: Deal 50 dmg",
        "oath_max": 50,
        "needs_target": {"passive": False, "attack": True, "signature": True},
        "auto_passive": True,
    },
    "Lancer": {
        "hp": 70,
        "passive": "Momentum: +5 dmg after swap",
        "attack": "Stab: 15 dmg front/adj",
        "signature": "Sweep: 20 dmg + 10 adj",
        "oath_desc": "Flying Spear: Swap 3 times",
        "oath_max": 3,
        "needs_target": {"passive": False, "attack": True, "signature": True},
        "auto_passive": True,
    },
    "Cleric": {
        "hp": 75,
        "passive": "Aura: Adj allies ignore debuffs",
        "attack": "Jab: 10 dmg, Weaken",
        "signature": "Silence: 20 dmg, Wind target",
        "oath_desc": "Angel: Weaken 3 enemies",
        "oath_max": 3,
        "needs_target": {"passive": False, "attack": True, "signature": True},
        "auto_passive": True,
    },
    "Armourer": {
        "hp": 75,
        "passive": "Whetstone: +5 dmg to adj ally",
        "attack": "Flatten: 15 dmg",
        "signature": "Re-Equip: +20 Arm adj allies",
        "oath_desc": "Guardian: Boost 3 allies",
        "oath_max": 3,
        "needs_target": {"passive": True, "attack": True, "signature": False},
        "auto_passive": False,
    },
    "Slayer": {
        "hp": 65,
        "passive": "Opportunist: +5 dmg if empty adj",
        "attack": "Cleave: 20 dmg (+5 if winded)",
        "signature": "Inferno: 50 dmg, self 20 pierce",
        "oath_desc": "Kill Contract: Land final blow",
        "oath_max": 1,
        "needs_target": {"passive": False, "attack": True, "signature": True},
        "auto_passive": True,
    },
}


# --- Classes ---
class Card:
    def __init__(self, name, x, y, owner):
        self.name = name
        self.data = CARD_DATABASE[name]
        self.rect = pygame.Rect(x, y, 130, 165)
        self.owner = owner

        # Stats
        self.max_hp = self.data["hp"]
        self.hp = self.max_hp
        self.armour = 0
        self.is_dead = False

        # States
        self.winded_turns = 0
        self.rooted = False
        self.poisoned = False
        self.weakened = False
        self.just_swapped = False
        self.whetstone_buff = False

        # Promotion & Oath
        self.signature_used = False
        self.promoted = False
        self.oath_progress = 0

        # UI Selection & Targeting
        self.selected = False
        self.valid_target = False
        self.is_current_target = False

    def draw(self, surface):
        if self.is_dead:
            pygame.draw.rect(surface, (80, 50, 30), self.rect, 2, border_radius=14)
            dead_txt = small_font.render("SLAIN", True, (180, 140, 110))
            surface.blit(dead_txt, (self.rect.centerx - dead_txt.get_width() // 2, self.rect.centery - 10))
            return

        # Outer glow ring for the currently highlighted target card
        if self.is_current_target:
            glow_rect = self.rect.inflate(12, 12)
            pygame.draw.rect(surface, TARGET_GLOW, glow_rect, 4, border_radius=18)

        # Transparent surface so rounded corners clip cleanly even when rotated
        card_surf = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)

        if self.is_current_target:
            fill_color = TARGET_FILL
            border_color = BRIGHT_RED
        elif self.valid_target:
            fill_color = SOFT_GREEN
            border_color = DARK_GREEN
        elif self.winded_turns > 0:
            fill_color = GRAY
            border_color = BLACK
        elif self.selected:
            fill_color = YELLOW
            border_color = GOLD if self.promoted else BLACK
        else:
            fill_color = WHITE
            border_color = GOLD if self.promoted else BLACK

        # Rounded card body and border
        pygame.draw.rect(card_surf, fill_color, card_surf.get_rect(), border_radius=14)
        pygame.draw.rect(card_surf, border_color, card_surf.get_rect(), 4, border_radius=14)

        # Name
        name_text = pygame.font.SysFont("aptos", 23, bold=True).render(self.name, True, BLACK)
        card_surf.blit(name_text, (8, 7))

        # HP & Armour pill
        pygame.draw.rect(card_surf, (235, 235, 235), (6, 28, 118, 20), border_radius=6)
        hp_text = small_font.render(f"HP:{self.hp}", True, RED)
        arm_text = small_font.render(f"ARM:{self.armour}", True, BLUE)
        card_surf.blit(hp_text, (8, 30))
        card_surf.blit(arm_text, (62, 30))

        # Abilities (Names only)
        if self.winded_turns > 0:
            wind_txt = small_font.render("WINDED", True, RED)
            card_surf.blit(wind_txt, (65 - wind_txt.get_width() // 2, 78))
        else:
            passive_name = self.data["passive"].split(":")[0]
            attack_name = self.data["attack"].split(":")[0]
            signature_name = self.data["signature"].split(":")[0]

            passive_prefix = "P:" if self.data["auto_passive"] else "1:"
            card_surf.blit(tiny_font.render(f"{passive_prefix} {passive_name}", True, BLUE), (8, 54))
            card_surf.blit(tiny_font.render(f"2: {attack_name}", True, RED), (8, 74))

            sig_color = GRAY if (self.signature_used and not self.promoted) else PURPLE
            card_surf.blit(tiny_font.render(f"3: {signature_name}", True, sig_color), (8, 94))

        # Status ailments / buffs
        statuses = []
        if self.rooted:
            statuses.append("Root")
        if self.poisoned:
            statuses.append("Psn")
        if self.weakened:
            statuses.append("Wk")
        if self.just_swapped:
            statuses.append("Swap")
        if self.whetstone_buff:
            statuses.append("Whet")
        if statuses:
            card_surf.blit(tiny_font.render(" ".join(statuses), True, RED), (8, 116))

        # Oath Tracker
        oath_color = GOLD if self.promoted else BLACK
        oath_txt = "PROMOTED" if self.promoted else f"Oath: {self.oath_progress}/{self.data['oath_max']}"
        card_surf.blit(tiny_font.render(oath_txt, True, oath_color), (8, 140))

        if self.owner == "P2":
            card_surf = pygame.transform.rotate(card_surf, 180)

        surface.blit(card_surf, (self.rect.x, self.rect.y))

        # Draw upright "TARGET" pill badge above/below highlighted target card
        if self.is_current_target:
            badge = tiny_font.render("TARGET", True, WHITE)
            badge_rect = pygame.Rect(0, 0, badge.get_width() + 12, badge.get_height() + 4)
            badge_rect.centerx = self.rect.centerx
            badge_rect.bottom = self.rect.top - 4
            if badge_rect.top < 4:
                badge_rect.top = self.rect.bottom + 4
            pygame.draw.rect(surface, BRIGHT_RED, badge_rect, border_radius=6)
            surface.blit(badge, (badge_rect.x + 6, badge_rect.y + 2))


class GameManager:
    def __init__(self):
        self.state = "START"
        self.battle_substate = "ACTION_READY"
        self.turn = "P1"
        self.winner = None
        self.combat_log = "Welcome to Vanguard!"
        self.pending_action = None
        self.swap_used = False
        self.passive_used = False

        # Target selection tracking
        self.valid_targets = []
        self.target_index = 0

        # Main Menu Buttons
        self.start_btn = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2, 250, 60)
        self.quit_btn = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2 + 80, 250, 60)
        self.restart_btn = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2 + 40, 250, 60)

        # Draft Phase Variables
        self.available_classes = list(CARD_DATABASE.keys())
        self.draft_cursor = 0
        self.p1_deck = []
        self.p2_deck = []

        self.draft_display_cards = []
        for i, name in enumerate(self.available_classes):
            self.draft_display_cards.append(Card(name, 25 + (i * 160), 250, "Neutral"))

        self.p1_cards = []
        self.p2_cards = []

    def reset_game(self):
        self.state = "DRAFT_P1"
        self.battle_substate = "ACTION_READY"
        self.turn = "P1"
        self.winner = None
        self.combat_log = "Welcome to Vanguard!"
        self.pending_action = None
        self.swap_used = False
        self.passive_used = False
        self.valid_targets = []
        self.target_index = 0
        self.draft_cursor = 0
        self.p1_deck = []
        self.p2_deck = []
        self.p1_cards = []
        self.p2_cards = []

    def start_battle(self):
        self.p1_cards = [Card(name, 100 + (i * 220), 450, "P1") for i, name in enumerate(self.p1_deck)]
        self.p2_cards = [Card(name, 100 + (i * 220), 50, "P2") for i, name in enumerate(self.p2_deck)]
        self.p1_cards[0].selected = True
        self.apply_cleric_auras()
        self.state = "BATTLE"

    def get_team(self, owner):
        return self.p1_cards if owner == "P1" else self.p2_cards

    def get_adjacent_cards(self, card, alive_only=True):
        team = self.get_team(card.owner)
        if card not in team:
            return []
        idx = team.index(card)
        adj = []
        for offset in (-1, 1):
            n_idx = idx + offset
            if 0 <= n_idx < len(team):
                neighbor = team[n_idx]
                if not alive_only or not neighbor.is_dead:
                    adj.append(neighbor)
        return adj

    def apply_cleric_auras(self):
        for team in (self.p1_cards, self.p2_cards):
            for c in team:
                if c.name == "Cleric" and not c.is_dead:
                    for ally in self.get_adjacent_cards(c, alive_only=True):
                        ally.rooted = False
                        ally.poisoned = False
                        ally.weakened = False

    def get_active_card(self):
        cards = self.get_team(self.turn)
        for c in cards:
            if c.selected and not c.is_dead:
                return c
        for c in cards:
            if not c.is_dead:
                c.selected = True
                return c
        return None

    def get_attackable_enemies(self, card):
        """Archer & Lancer can hit the enemy in front and adjacent enemies; others only front."""
        my_team = self.get_team(card.owner)
        enemy_team = self.p2_cards if card.owner == "P1" else self.p1_cards
        if card not in my_team:
            return []

        idx = my_team.index(card)
        if card.name in ("Archer", "Lancer"):
            candidate_indices = [idx - 1, idx, idx + 1]
        else:
            candidate_indices = [idx]

        valid_targets = []
        for t_idx in candidate_indices:
            if 0 <= t_idx < len(enemy_team):
                enemy = enemy_team[t_idx]
                if not enemy.is_dead:
                    valid_targets.append(enemy)
        return valid_targets

    def get_allies(self, card):
        adj = self.get_adjacent_cards(card, alive_only=True)
        if adj:
            return adj
        allies = self.get_team(self.turn)
        return [a for a in allies if not a.is_dead and a != card]

    def set_target_selection(self, targets):
        self.clear_target_highlights()
        self.valid_targets = targets
        self.target_index = 0
        for i, t in enumerate(self.valid_targets):
            t.valid_target = True
            t.is_current_target = (i == 0)
        self.battle_substate = "TARGET_SELECT"

    def cycle_target(self, direction):
        if not self.valid_targets:
            return
        self.valid_targets[self.target_index].is_current_target = False
        self.target_index = (self.target_index + direction) % len(self.valid_targets)
        self.valid_targets[self.target_index].is_current_target = True

    def clear_target_highlights(self):
        for c in self.p1_cards + self.p2_cards:
            c.valid_target = False
            c.is_current_target = False
        self.valid_targets = []
        self.target_index = 0

    def check_oath_promotion(self, card):
        if not card.promoted and card.oath_progress >= card.data["oath_max"]:
            card.oath_progress = card.data["oath_max"]
            card.promoted = True
            self.combat_log += f" {card.name} PROMOTED!"

    def apply_damage(self, source, target, amount, pierce=False):
        final_dmg = max(0, amount)
        damage_blocked = 0

        if target.name == "Knight" and final_dmg > 0:
            target.oath_progress += final_dmg
            self.check_oath_promotion(target)

        if not pierce and target.armour > 0:
            if target.armour >= final_dmg:
                damage_blocked = final_dmg
                target.armour -= final_dmg
                final_dmg = 0
            else:
                damage_blocked = target.armour
                final_dmg -= target.armour
                target.armour = 0

        target.hp -= final_dmg
        self.combat_log = f"{source.name} hit {target.name} for {final_dmg} dmg! (Blocked: {damage_blocked})"

        if source.name == "Archer":
            source.oath_progress += final_dmg
            self.check_oath_promotion(source)

        if target.hp <= 0:
            target.hp = 0
            target.is_dead = True
            self.combat_log += f" {target.name} was SLAIN!"
            if source.name == "Slayer":
                source.oath_progress += 1
                self.check_oath_promotion(source)

        self.check_win_condition()

    def check_win_condition(self):
        p1_alive = any(not c.is_dead for c in self.p1_cards)
        p2_alive = any(not c.is_dead for c in self.p2_cards)
        if not p2_alive:
            self.winner = "Player 1"
            self.state = "GAME_OVER"
        elif not p1_alive:
            self.winner = "Player 2"
            self.state = "GAME_OVER"

    def execute_targeted_action(self, card, target):
        if self.pending_action == "passive":
            if card.name == "Knight":
                target.armour += 5
                self.combat_log = f"Knight used Blockade: +5 Armour to {target.name}!"
            elif card.name == "Armourer":
                target.whetstone_buff = True
                card.oath_progress += 1
                self.check_oath_promotion(card)
                self.combat_log = f"Armourer used Whetstone: +5 dmg on {target.name}'s next attack!"

            self.passive_used = True
            self.clear_target_highlights()
            self.battle_substate = "ACTION_READY"
            self.pending_action = None
            return

        # Calculate attack / signature damage
        is_pierce = (card.name == "Archer")
        bonus_dmg = 0
        if card.whetstone_buff:
            bonus_dmg += 5
            card.whetstone_buff = False
        if card.name == "Lancer" and card.just_swapped:
            bonus_dmg += 5
        if card.name == "Slayer":
            team = self.get_team(card.owner)
            idx = team.index(card)
            has_empty_adj = any(
                0 <= idx + off < len(team) and team[idx + off].is_dead
                for off in (-1, 1)
            )
            if has_empty_adj:
                bonus_dmg += 5
        if card.weakened:
            bonus_dmg -= 5

        if self.pending_action == "attack":
            base_map = {
                "Knight": 15,
                "Archer": 20,
                "Lancer": 15,
                "Cleric": 10,
                "Armourer": 15,
                "Slayer": 25 if target.winded_turns > 0 else 20,
            }
            dmg = base_map.get(card.name, 15) + bonus_dmg
            self.apply_damage(card, target, dmg, pierce=is_pierce)

            if not target.is_dead:
                if card.name == "Knight":
                    target.rooted = True
                elif card.name == "Cleric":
                    target.weakened = True
                    card.oath_progress += 1
                    self.check_oath_promotion(card)

            self.apply_cleric_auras()
            if self.state != "GAME_OVER":
                self.end_turn()

        elif self.pending_action == "signature":
            if card.name == "Archer":
                self.apply_damage(card, target, 20 + bonus_dmg, pierce=True)
                if not target.is_dead:
                    target.poisoned = True
            elif card.name == "Lancer":
                self.apply_damage(card, target, 20 + bonus_dmg, pierce=False)
                for adj_enemy in self.get_adjacent_cards(target, alive_only=True):
                    if self.state != "GAME_OVER":
                        self.apply_damage(card, adj_enemy, 10, pierce=False)
            elif card.name == "Cleric":
                self.apply_damage(card, target, 20 + bonus_dmg, pierce=False)
                if not target.is_dead:
                    target.winded_turns = 2
            elif card.name == "Slayer":
                self.apply_damage(card, target, 50 + bonus_dmg, pierce=False)
                if self.state != "GAME_OVER" and not card.is_dead:
                    card.hp = max(0, card.hp - 20)
                    if card.hp == 0:
                        card.is_dead = True
                    self.check_win_condition()

            card.signature_used = True
            card.winded_turns = 2
            self.apply_cleric_auras()
            if self.state != "GAME_OVER":
                self.end_turn()

    def end_turn(self):
        curr_cards = self.get_team(self.turn)
        for c in curr_cards:
            c.just_swapped = False
            if not c.is_dead and c.poisoned:
                c.hp = max(0, c.hp - 5)
                if c.hp == 0:
                    c.is_dead = True

        self.check_win_condition()
        if self.state == "GAME_OVER":
            return

        self.clear_target_highlights()
        for c in self.p1_cards + self.p2_cards:
            c.selected = False

        self.turn = "P2" if self.turn == "P1" else "P1"
        self.battle_substate = "ACTION_READY"
        self.pending_action = None
        self.swap_used = False
        self.passive_used = False

        next_cards = self.get_team(self.turn)
        for c in next_cards:
            if c.winded_turns > 0:
                c.winded_turns -= 1
            c.rooted = False

        self.apply_cleric_auras()

        selected_any = False
        for c in next_cards:
            if not c.is_dead and c.winded_turns == 0:
                c.selected = True
                selected_any = True
                break

        if not selected_any:
            for c in next_cards:
                if not c.is_dead:
                    c.selected = True
                    break

    def handle_mouse_motion(self, pos):
        if self.state in ["DRAFT_P1", "DRAFT_P2"]:
            for i, c in enumerate(self.draft_display_cards):
                if c.rect.collidepoint(pos):
                    self.draft_cursor = i
                    break

        elif self.state == "BATTLE" and self.battle_substate == "TARGET_SELECT":
            if not self.valid_targets:
                return
            for i, t in enumerate(self.valid_targets):
                if t.rect.collidepoint(pos):
                    if 0 <= self.target_index < len(self.valid_targets):
                        self.valid_targets[self.target_index].is_current_target = False
                    self.target_index = i
                    t.is_current_target = True
                    break

    def handle_mouse(self, event):
        if event.button != 1:
            return

        if self.state == "START":
            if self.start_btn.collidepoint(event.pos):
                self.state = "DRAFT_P1"
            elif self.quit_btn.collidepoint(event.pos):
                pygame.quit()
                sys.exit()
            return

        if self.state == "GAME_OVER":
            if self.restart_btn.collidepoint(event.pos):
                self.reset_game()
            return

        if self.state in ["DRAFT_P1", "DRAFT_P2"]:
            for i, c in enumerate(self.draft_display_cards):
                if c.rect.collidepoint(event.pos):
                    self.draft_cursor = i
                    self.select_draft_card(c.name)
                    break
            return

        if self.state == "BATTLE":
            if self.battle_substate == "TARGET_SELECT":
                for i, t in enumerate(self.valid_targets):
                    if t.rect.collidepoint(event.pos):
                        self.target_index = i
                        card = self.get_active_card()
                        if card:
                            self.execute_targeted_action(card, t)
                        return
            elif self.battle_substate == "ACTION_READY":
                cards = self.get_team(self.turn)
                for c in cards:
                    if not c.is_dead and c.rect.collidepoint(event.pos):
                        for other in cards:
                            other.selected = False
                        c.selected = True
                        return

    def select_draft_card(self, selected_class):
        if self.state == "DRAFT_P1":
            if len(self.p1_deck) < 4 and selected_class not in self.p1_deck:
                self.p1_deck.append(selected_class)
            if len(self.p1_deck) == 4:
                self.state = "DRAFT_P2"
                self.draft_cursor = 0
        elif self.state == "DRAFT_P2":
            if len(self.p2_deck) < 4 and selected_class not in self.p2_deck:
                self.p2_deck.append(selected_class)
            if len(self.p2_deck) == 4:
                self.start_battle()

    def handle_keydown(self, event):
        # --- DRAFT UI ---
        if self.state in ["DRAFT_P1", "DRAFT_P2"]:
            if event.key == pygame.K_LEFT:
                self.draft_cursor = max(0, self.draft_cursor - 1)
            elif event.key == pygame.K_RIGHT:
                self.draft_cursor = min(5, self.draft_cursor + 1)
            elif event.key == pygame.K_RETURN:
                self.select_draft_card(self.available_classes[self.draft_cursor])
            return

        # --- BATTLE CONTROLS ---
        if self.state == "BATTLE":
            card = self.get_active_card()
            if not card or card.is_dead:
                return

            if self.battle_substate == "ACTION_READY":
                mods = pygame.key.get_mods()

                # Selecting or Swapping adjacent cards
                if event.key in [pygame.K_LEFT, pygame.K_RIGHT]:
                    direction = -1 if event.key == pygame.K_LEFT else 1
                    cards = self.get_team(self.turn)

                    curr = -1
                    for i, c in enumerate(cards):
                        if c.selected:
                            curr = i
                            break

                    if curr != -1:
                        if mods & pygame.KMOD_SHIFT:
                            if self.swap_used:
                                self.combat_log = "You can only swap once per turn!"
                                return

                            new_idx = curr + direction
                            if 0 <= new_idx < len(cards):
                                c1, c2 = cards[curr], cards[new_idx]
                                if c1.rooted or c2.rooted or c1.winded_turns > 0 or c2.winded_turns > 0:
                                    self.combat_log = "Rooted or Winded units cannot swap!"
                                    return

                                cards[curr], cards[new_idx] = cards[new_idx], cards[curr]
                                for i, c in enumerate(cards):
                                    c.rect.x = 100 + (i * 220)

                                c1.just_swapped = True
                                c2.just_swapped = True
                                for c in (c1, c2):
                                    if c.name == "Lancer" and not c.promoted:
                                        c.oath_progress += 1
                                        self.check_oath_promotion(c)

                                self.apply_cleric_auras()
                                self.swap_used = True
                                self.combat_log = f"Swapped {c1.name} & {c2.name}! Choose an action or SPACE to end."
                        else:
                            alive_cards = [c for c in cards if not c.is_dead]
                            if alive_cards:
                                curr_alive = 0
                                for i, ac in enumerate(alive_cards):
                                    if ac.selected:
                                        curr_alive = i
                                        ac.selected = False
                                        break
                                new_alive_idx = (curr_alive + direction) % len(alive_cards)
                                alive_cards[new_alive_idx].selected = True
                    return

                action = None
                if event.key == pygame.K_1:
                    action = "passive"
                elif event.key == pygame.K_2:
                    action = "attack"
                elif event.key == pygame.K_3 and (not card.signature_used or card.promoted):
                    action = "signature"
                elif event.key == pygame.K_SPACE:
                    self.end_turn()
                    return

                if action:
                    if card.winded_turns > 0:
                        self.combat_log = f"{card.name} is WINDED and cannot act!"
                        return

                    if action == "passive":
                        if card.data.get("auto_passive", False):
                            self.combat_log = f"{card.name}'s passive is automatic and always active!"
                            return
                        if self.passive_used:
                            self.combat_log = "You already used a passive ability this turn!"
                            return

                    needs_target = card.data["needs_target"][action]
                    if needs_target:
                        targets = self.get_allies(card) if action == "passive" else self.get_attackable_enemies(card)
                        if not targets:
                            self.combat_log = f"No valid targets in range for {card.name}'s {action}!"
                            return

                        self.pending_action = action
                        self.set_target_selection(targets)
                    else:
                        if action == "signature":
                            if card.name == "Knight":
                                card.armour += 10
                                for adj in self.get_adjacent_cards(card, alive_only=True):
                                    adj.armour += 10
                                self.combat_log = "Knight used Bastion: +10 Armour to self & adjacent allies!"
                            elif card.name == "Armourer":
                                for adj in self.get_adjacent_cards(card, alive_only=True):
                                    adj.armour += 20
                                self.combat_log = "Armourer used Re-Equip: +20 Armour to adjacent allies!"

                            card.signature_used = True
                            card.winded_turns = 2
                            self.end_turn()

            elif self.battle_substate == "TARGET_SELECT":
                if event.key == pygame.K_LEFT:
                    self.cycle_target(-1)
                elif event.key == pygame.K_RIGHT:
                    self.cycle_target(1)
                elif event.key == pygame.K_RETURN:
                    if self.valid_targets:
                        target = self.valid_targets[self.target_index]
                        self.execute_targeted_action(card, target)
                elif event.key in [pygame.K_BACKSPACE, pygame.K_ESCAPE]:
                    self.clear_target_highlights()
                    self.battle_substate = "ACTION_READY"
                    self.pending_action = None

    def draw(self, surface):
        surface.blit(bg, (0, 0))

        # --- DRAW START UI ---
        if self.state == "START":
            title = title_font.render("VANGUARD", True, GOLD)
            surface.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 150))

            mouse_pos = pygame.mouse.get_pos()
            start_color = GREEN if self.start_btn.collidepoint(mouse_pos) else BLUE
            quit_color = BRIGHT_RED if self.quit_btn.collidepoint(mouse_pos) else RED

            pygame.draw.rect(surface, start_color, self.start_btn, border_radius=12)
            pygame.draw.rect(surface, quit_color, self.quit_btn, border_radius=12)

            start_txt = font.render("START GAME", True, WHITE)
            quit_txt = font.render("QUIT", True, WHITE)
            surface.blit(start_txt, (self.start_btn.centerx - start_txt.get_width() // 2, self.start_btn.centery - start_txt.get_height() // 2))
            surface.blit(quit_txt, (self.quit_btn.centerx - quit_txt.get_width() // 2, self.quit_btn.centery - quit_txt.get_height() // 2))
            return

        # --- DRAW DRAFT UI ---
        if self.state in ["DRAFT_P1", "DRAFT_P2"]:
            player_txt = "Player 1" if self.state == "DRAFT_P1" else "Player 2"
            title = font.render(f"{player_txt}: Choose 4 Unique Cards", True, GOLD)
            surface.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

            controls = small_font.render("Use LEFT/RIGHT arrows to browse & ENTER (or click) to select.", True, WHITE)
            surface.blit(controls, (WIDTH // 2 - controls.get_width() // 2, 100))

            p1_count = small_font.render(f"P1 Drafted: {len(self.p1_deck)}/4", True, BLUE)
            p2_count = small_font.render(f"P2 Drafted: {len(self.p2_deck)}/4", True, RED)
            surface.blit(p1_count, (50, 150))
            surface.blit(p2_count, (WIDTH - 200, 150))

            current_deck = self.p1_deck if self.state == "DRAFT_P1" else self.p2_deck

            for i, c in enumerate(self.draft_display_cards):
                c.selected = (i == self.draft_cursor)
                c.draw(surface)

                if c.name in current_deck:
                    overlay = pygame.Surface((c.rect.width, c.rect.height), pygame.SRCALPHA)
                    pygame.draw.rect(overlay, (0, 0, 0, 130), overlay.get_rect(), border_radius=14)
                    surface.blit(overlay, (c.rect.x, c.rect.y))

                    picked_txt = huge_font.render("PICKED", True, RED)
                    picked_txt = pygame.transform.rotate(picked_txt, 45)
                    txt_rect = picked_txt.get_rect(center=c.rect.center)
                    surface.blit(picked_txt, txt_rect)
            return

        # --- DRAW GAME OVER UI ---
        if self.state == "GAME_OVER":
            win_txt = title_font.render(f"{self.winner} Wins!", True, GOLD)
            surface.blit(win_txt, (WIDTH // 2 - win_txt.get_width() // 2, HEIGHT // 2 - 120))

            mouse_pos = pygame.mouse.get_pos()
            btn_color = GREEN if self.restart_btn.collidepoint(mouse_pos) else BLUE
            pygame.draw.rect(surface, btn_color, self.restart_btn, border_radius=12)
            restart_txt = font.render("PLAY AGAIN", True, WHITE)
            surface.blit(restart_txt, (self.restart_btn.centerx - restart_txt.get_width() // 2, self.restart_btn.centery - restart_txt.get_height() // 2))
            return

        # --- DRAW BATTLE UI ---
        turn_txt = font.render(f"{self.turn}'s Turn", True, WHITE)
        surface.blit(turn_txt, (12, 10))

        state_txt = small_font.render(f"Phase: {self.battle_substate}", True, YELLOW)
        surface.blit(state_txt, (12, 46))

        swap_color = GRAY if self.swap_used else GREEN
        swap_status = "Swap: USED" if self.swap_used else "Swap: READY (SHIFT+L/R)"
        swap_txt = small_font.render(swap_status, True, swap_color)
        surface.blit(swap_txt, (12, 72))

        if self.battle_substate == "TARGET_SELECT":
            controls = "TARGET MODE: L/R Arrows or Mouse to Highlight Target | ENTER / Click to Confirm | BACKSPACE: Cancel"
        else:
            controls = "L/R: Select | SHIFT+L/R: Swap | 1: Passive | 2: Attack | 3: Signature | SPACE: End Turn"

        controls_txt = small_font.render(controls, True, WHITE)
        surface.blit(controls_txt, (WIDTH // 2 - controls_txt.get_width() // 2, HEIGHT - 32))

        log_surf = font.render(self.combat_log, True, YELLOW)
        surface.blit(log_surf, (WIDTH // 2 - log_surf.get_width() // 2, HEIGHT // 2 - 20))

        for c in self.p1_cards + self.p2_cards:
            c.draw(surface)


# --- Main Game Loop ---
def main():
    clock = pygame.time.Clock()
    game = GameManager()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                game.handle_keydown(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and game.state == "START" and game.quit_btn.collidepoint(event.pos):
                    running = False
                else:
                    game.handle_mouse(event)
            elif event.type == pygame.MOUSEMOTION:
                game.handle_mouse_motion(event.pos)

        if not running:
            break

        game.draw(screen)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()