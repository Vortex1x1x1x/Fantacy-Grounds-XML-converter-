#!/usr/bin/env python3
"""Fantasy Grounds XML to beginner-friendly 5e-style PDF sheet."""

from __future__ import annotations

import argparse
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


ABILITY_ORDER = [
    ("strength", "STR"),
    ("dexterity", "DEX"),
    ("constitution", "CON"),
    ("intelligence", "INT"),
    ("wisdom", "WIS"),
    ("charisma", "CHA"),
]

SKILLS = {
    "athletics": "strength",
    "acrobatics": "dexterity",
    "sleightofhand": "dexterity",
    "stealth": "dexterity",
    "arcana": "intelligence",
    "history": "intelligence",
    "investigation": "intelligence",
    "nature": "intelligence",
    "religion": "intelligence",
    "animalhandling": "wisdom",
    "insight": "wisdom",
    "medicine": "wisdom",
    "perception": "wisdom",
    "survival": "wisdom",
    "deception": "charisma",
    "intimidation": "charisma",
    "performance": "charisma",
    "persuasion": "charisma",
}

LEVEL_TO_PROF = {1: 2, 5: 3, 9: 4, 13: 5, 17: 6}


@dataclass
class Attack:
    name: str
    attack_bonus: int
    damage: str
    notes: str = ""


@dataclass
class Spell:
    name: str
    level: str
    save_dc: int | None = None
    attack_bonus: int | None = None
    damage: str = ""


@dataclass
class CharacterSheet:
    name: str = "Unknown Adventurer"
    race: str = ""
    clazz: str = ""
    level: int = 1
    background: str = ""
    alignment: str = ""
    experience: str = ""
    proficiency_bonus: int = 2
    armor_class: str = ""
    initiative: str = ""
    speed: str = ""
    hit_points: str = ""
    hit_dice: str = ""
    passive_perception: str = ""
    abilities: dict[str, int] = field(default_factory=dict)
    saves: dict[str, int] = field(default_factory=dict)
    skills: dict[str, int] = field(default_factory=dict)
    attacks: list[Attack] = field(default_factory=list)
    spells: list[Spell] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    equipment: list[str] = field(default_factory=list)


def ability_modifier(score: int) -> int:
    return math.floor((score - 10) / 2)


def format_mod(mod: int) -> str:
    return f"{mod:+d}"


def prof_from_level(level: int) -> int:
    prof = 2
    for threshold, candidate in LEVEL_TO_PROF.items():
        if level >= threshold:
            prof = candidate
    return prof


def _norm(tag: str) -> str:
    return tag.lower().replace(" ", "").replace("_", "")


def _first_text(root: ET.Element, names: Iterable[str], default: str = "") -> str:
    normalized = {_norm(n) for n in names}
    for elem in root.iter():
        if _norm(elem.tag) in normalized and elem.text and elem.text.strip():
            return elem.text.strip()
    return default


def _iter_nodes_by_tag(root: ET.Element, tag_names: Iterable[str]) -> Iterable[ET.Element]:
    normalized = {_norm(n) for n in tag_names}
    for elem in root.iter():
        if _norm(elem.tag) in normalized:
            yield elem


def parse_character(xml_path: Path) -> CharacterSheet:
    root = ET.parse(xml_path).getroot()
    sheet = CharacterSheet()

    sheet.name = _first_text(root, ["name", "charactername"], sheet.name)
    sheet.race = _first_text(root, ["race"], "")
    sheet.clazz = _first_text(root, ["class", "classes", "classname"], "")
    level_txt = _first_text(root, ["level", "totallevel"], "1")
    try:
        sheet.level = int(level_txt)
    except ValueError:
        sheet.level = 1
    sheet.background = _first_text(root, ["background"], "")
    sheet.alignment = _first_text(root, ["alignment"], "")
    sheet.experience = _first_text(root, ["exp", "experience"], "")
    sheet.proficiency_bonus = prof_from_level(sheet.level)

    sheet.armor_class = _first_text(root, ["ac", "armorclass"], "")
    sheet.initiative = _first_text(root, ["initiative"], "")
    sheet.speed = _first_text(root, ["speed"], "")
    sheet.hit_points = _first_text(root, ["hp", "hitpoints", "hptotal"], "")
    sheet.hit_dice = _first_text(root, ["hitdice", "hd"], "")
    sheet.passive_perception = _first_text(root, ["passiveperception", "passive"], "")

    for ability, _abbr in ABILITY_ORDER:
        txt = _first_text(root, [ability, f"{ability}score", f"{ability}total"], "10")
        try:
            score = int(txt)
        except ValueError:
            score = 10
        sheet.abilities[ability] = score

    for skill, ability in SKILLS.items():
        skill_txt = _first_text(root, [skill, f"{skill}bonus"], "")
        if skill_txt:
            try:
                sheet.skills[skill] = int(skill_txt)
                continue
            except ValueError:
                pass
        sheet.skills[skill] = ability_modifier(sheet.abilities[ability])

    for ability, _abbr in ABILITY_ORDER:
        save_txt = _first_text(root, [f"save{ability}", f"{ability}save"], "")
        if save_txt:
            try:
                sheet.saves[ability] = int(save_txt)
                continue
            except ValueError:
                pass
        sheet.saves[ability] = ability_modifier(sheet.abilities[ability])

    for weapon_list in _iter_nodes_by_tag(root, ["weaponlist", "attacks"]):
        for entry in list(weapon_list):
            name = _first_text(entry, ["name"], "")
            if not name:
                continue
            attack_bonus_txt = _first_text(entry, ["attackbonus", "bonus", "tohit"], "")
            if attack_bonus_txt:
                try:
                    attack_bonus = int(attack_bonus_txt)
                except ValueError:
                    attack_bonus = 0
            else:
                attack_bonus = sheet.proficiency_bonus + ability_modifier(sheet.abilities["strength"])
            damage = _first_text(entry, ["damage", "damagedice"], "1d6")
            notes = _first_text(entry, ["properties", "notes"], "")
            sheet.attacks.append(Attack(name=name, attack_bonus=attack_bonus, damage=damage, notes=notes))

    for spell_list in _iter_nodes_by_tag(root, ["spelllist", "powers", "spells"]):
        for entry in list(spell_list):
            name = _first_text(entry, ["name"], "")
            if not name:
                continue
            level = _first_text(entry, ["level"], "Cantrip")
            dc_txt = _first_text(entry, ["savedc", "dc"], "")
            atk_txt = _first_text(entry, ["attackbonus", "tohit"], "")
            dmg = _first_text(entry, ["damage", "roll"], "")
            try:
                dc = int(dc_txt) if dc_txt else None
            except ValueError:
                dc = None
            try:
                atk = int(atk_txt) if atk_txt else None
            except ValueError:
                atk = None
            sheet.spells.append(Spell(name=name, level=level, save_dc=dc, attack_bonus=atk, damage=dmg))

    features_text = _first_text(root, ["features", "traits", "specialabilities"], "")
    if features_text:
        sheet.features = [line.strip() for line in features_text.splitlines() if line.strip()]

    equipment_text = _first_text(root, ["inventory", "equipment", "gear"], "")
    if equipment_text:
        sheet.equipment = [line.strip() for line in equipment_text.splitlines() if line.strip()]

    return sheet


def _draw_box(c: canvas.Canvas, x: float, y: float, w: float, h: float, title: str) -> None:
    c.rect(x, y, w, h)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x + 4, y + h - 12, title)


def write_pdf(sheet: CharacterSheet, output_path: Path) -> None:
    c = canvas.Canvas(str(output_path), pagesize=letter)
    width, height = letter
    margin = 0.4 * inch

    c.setTitle(f"{sheet.name} - 5e Character Sheet")
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, height - margin, "D&D 5e Player Sheet (FG XML Converter)")

    c.setFont("Helvetica", 10)
    c.drawString(margin, height - margin - 18, f"Name: {sheet.name}")
    c.drawString(margin + 230, height - margin - 18, f"Class & Level: {sheet.clazz} {sheet.level}")
    c.drawString(margin, height - margin - 32, f"Race: {sheet.race}    Background: {sheet.background}")
    c.drawString(margin + 330, height - margin - 32, f"Alignment: {sheet.alignment}")

    top_y = height - margin - 220
    _draw_box(c, margin, top_y, 1.7 * inch, 2.6 * inch, "Abilities")
    y = top_y + 2.3 * inch
    for ability, abbr in ABILITY_ORDER:
        score = sheet.abilities.get(ability, 10)
        mod = ability_modifier(score)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin + 7, y, f"{abbr} {score}")
        c.setFont("Helvetica", 9)
        c.drawRightString(margin + 1.55 * inch, y, f"mod {format_mod(mod)}")
        y -= 20

    _draw_box(c, margin + 1.85 * inch, top_y, 2.0 * inch, 2.6 * inch, "Core")
    cx = margin + 1.95 * inch
    cy = top_y + 2.3 * inch
    core_lines = [
        f"Proficiency Bonus: {format_mod(sheet.proficiency_bonus)}",
        f"Armor Class: {sheet.armor_class}",
        f"Initiative: {sheet.initiative}",
        f"Speed: {sheet.speed}",
        f"Hit Points: {sheet.hit_points}",
        f"Hit Dice: {sheet.hit_dice}",
        f"Passive Perception: {sheet.passive_perception}",
    ]
    c.setFont("Helvetica", 9)
    for line in core_lines:
        c.drawString(cx, cy, line)
        cy -= 17

    _draw_box(c, margin + 3.95 * inch, top_y, 3.25 * inch, 2.6 * inch, "Attacks (new-player helpers)")
    ax = margin + 4.05 * inch
    ay = top_y + 2.3 * inch
    c.setFont("Helvetica", 8)
    if not sheet.attacks:
        c.drawString(ax, ay, "No attacks found in XML.")
    else:
        for attack in sheet.attacks[:8]:
            c.setFont("Helvetica-Bold", 8)
            c.drawString(ax, ay, attack.name)
            ay -= 11
            c.setFont("Helvetica", 8)
            c.drawString(ax + 8, ay, f"Attack Roll: d20 {format_mod(attack.attack_bonus)}")
            ay -= 10
            c.drawString(ax + 8, ay, f"Damage Roll: {attack.damage}")
            ay -= 10
            if attack.notes:
                c.drawString(ax + 8, ay, f"Notes: {attack.notes[:48]}")
                ay -= 10
            ay -= 3
            if ay < top_y + 15:
                break

    lower_y = top_y - 2.8 * inch
    _draw_box(c, margin, lower_y, 3.6 * inch, 2.6 * inch, "Saving Throws & Skills")
    sy = lower_y + 2.3 * inch
    c.setFont("Helvetica", 8)
    for ability, abbr in ABILITY_ORDER:
        c.drawString(margin + 8, sy, f"{abbr} Save {format_mod(sheet.saves.get(ability, 0))}")
        sy -= 10
    sy -= 4
    for skill, bonus in sorted(sheet.skills.items()):
        label = skill.replace("of", " of ").title()
        c.drawString(margin + 8, sy, f"{label}: {format_mod(bonus)}")
        sy -= 9
        if sy < lower_y + 10:
            break

    _draw_box(c, margin + 3.8 * inch, lower_y, 3.4 * inch, 2.6 * inch, "Spells & Rules Helpers")
    py = lower_y + 2.3 * inch
    c.setFont("Helvetica", 8)
    if not sheet.spells:
        c.drawString(margin + 3.9 * inch, py, "No spells found in XML.")
    else:
        for spell in sheet.spells[:9]:
            helper = []
            if spell.attack_bonus is not None:
                helper.append(f"Atk d20 {format_mod(spell.attack_bonus)}")
            if spell.save_dc is not None:
                helper.append(f"Save DC {spell.save_dc}")
            if spell.damage:
                helper.append(f"Dmg {spell.damage}")
            c.drawString(margin + 3.9 * inch, py, f"{spell.name} ({spell.level}) - {'; '.join(helper)}")
            py -= 11
            if py < lower_y + 10:
                break

    c.showPage()
    c.save()


def convert_xml_to_pdf(xml_file: Path, output_pdf: Path) -> None:
    sheet = parse_character(xml_file)
    write_pdf(sheet, output_pdf)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Fantasy Grounds character XML to a 5e-style PDF.")
    parser.add_argument("xml_file", type=Path, help="Path to Fantasy Grounds character XML")
    parser.add_argument("output_pdf", type=Path, help="Path where the PDF will be written")
    args = parser.parse_args()

    convert_xml_to_pdf(args.xml_file, args.output_pdf)
    print(f"Wrote {args.output_pdf}")


if __name__ == "__main__":
    main()
