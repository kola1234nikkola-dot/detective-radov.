def _smart_copy_to_clipboard(text):
    import subprocess
    import os
    text_str = str(text).strip()

    # 1. Пробуем консольные утилиты (если есть termux-api или системный сервис)
    for cmd in [
        ['termux-clipboard-set'],
        ['xclip', '-selection', 'clipboard'],
        ['xsel', '--clipboard', '--input'],
        ['pbcopy']
    ]:
        try:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            p.communicate(input=text_str.encode('utf-8'), timeout=1)
            if p.returncode == 0:
                return True
        except Exception:
            pass

    # 2. Запасной вариант для консоли Pydroid 3: сохраняем код в файл last_save.txt
    try:
        save_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '.'
        save_path = os.path.join(save_dir, "last_save.txt")
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(text_str)
        print(f"📄 Android блокирует буфер из консоли, поэтому код сохранён в файл:\n   {save_path}")
        return True
    except Exception:
        pass

    return False


import sys, os, subprocess

# === ОБХОД ГЛЮКА PYDROID 3 (MIUI): перезапуск игры в дочернем процессе ===
if not os.environ.get("RADOV_CHILD"):
    os.environ["RADOV_CHILD"] = "1"
    result = subprocess.run([sys.executable, os.path.abspath(__file__)])
    input(f"\nИгра завершилась (код {result.returncode}). Нажми Enter...")
    sys.exit(0)
# =========================================================================

import zlib
import time
import random
import base64
import json
from difflib import SequenceMatcher
from game_data import cmd_dict, entity_dict, RADOV_RESPONSES, TROLL_REACTIONS, CHARACTER_OPINIONS

class DetectiveGame:
    DISPLAY_NAMES = {
        "цианид": "🧪 Запах цианида (цианид)",
        "серый_ворс": "🧵 Серый технический ворс (серый_ворс)",
        "документы_радова": "📄 Документы доктора Радова (документы_радова)",
        "чертежи_омега": "📐 Чертежи проекта «Омега» (чертежи_омега)",
        "визит_лиама": "📋 Журнал посетителей",
        "журнал_доступа": "📋 Лог доступа серверной (журнал_доступа)",
        "способ_убийства": "⚡ Разряд через смарт-часы (способ_убийства)",
        "запись_камер": "📹 Запись камер наблюдения (запись_камер)",
        "записка": "📝 Смятая записка с кодом (записка)",
        "код_от_сейфа": "🔢 Код от сейфа: 884129 (код_от_сейфа)",
        "флешка_вайса": "💾 Флешка Вайса (флешка_вайса)",
        "флешка_расшифрована": "🔓 Расшифрованный архив флешки (флешка_расшифрована)",
        "смарт_часы": "⌚ Смарт-часы Радова (смарт_часы)",
        "чашка_чая": "🍵 Опрокинутая чашка со следами цианида (чашка_чая)",
        "любовное_письмо": "💌 Любовное письмо секретаря Эмили к директору Вайсу (любовное_письмо)",
        "ампула_противоядия": "💉 Ампула противоядия (ампула_противоядия)",
        "селфи_вайса": "🤳 Селфи с директором Вайсом (селфи_вайса)",
        "парик_вайса": "💇 Запасной парик Вайса (парик_вайса)",
    }

    def format_item(self, key):
        return self.DISPLAY_NAMES.get(key, f"🔹 {key.replace('_', ' ').capitalize()} ({key})")

    def __init__(self):
        self.current_location = "место_преступления"
        self.inventory = set()
        self.discovered_clues = set()
        self.running = True
        self.turns = 0
        self.trust = {"секретарь": 3, "директор": 3, "техник": 3}
        self.camera_branch_active = False
        self.camera_restored = False
        self.camera_unlocked = False
        self.achievements = set()
        self.asked_bad_questions = 0
        self.secret_code_unlocked = False
        self.coffee_drunk = 0
        self.smoke_breaks = 0
        self.last_examined_obj = None
        self.consecutive_inspections = 0
        self.safe_inspections = 0
        self.bribed_by_liam = False
        self.emily_calmed = False

        self.total_clues_count = 9
        self.detailed_locations = {
            "место_преступления": "🔍 Детальный осмотр: Холодный свет люминесцентных ламп заливает лабораторию. Тело доктора Радова лежит у центрального терминала, рядом опрокинута чашка. На столе в беспорядке разбросаны бумаги и чертежи проекта «Омега», в стене утоплен массивный кодовый сейф, а приоткрытое окно выходит во внутренний двор — оттуда тянет лёгким сквозняком.",
            "офис_директора": "🔍 Детальный осмотр: Дорогой дубовый паркет, панорамное стекло во всю стену и запах дорогого табака. Директор Вайс стоит спиной у панорамного окна в беспроводной гарнитуре и с пеной у рта орёт в микрофон на совет директоров — сыплет заумными терминами про волатильность квантовых активов, хеджирование рисков, срочную докапитализацию и удержание котировок перед открытием азиатских бирж. За собственным криком он вообще не слышит, что происходит у него за спиной.",
            "серверная": "🔍 Детальный осмотр: В полумраке гудят стойки серверов и мигают зелёные индикаторы. Системный техник Лиам дежурит у главного терминала, рядом на полу стоит его рабочая сумка с инструментами. На стойке открыт электронный журнал доступа в помещение.",
            "приемная": "🔍 Детальный осмотр: Стерильный корпоративный холл с мягкими креслами и стеклянным ресепшеном. Секретарь Эмили нервно перебирает бумаги за стойкой, стараясь скрыть дрожь в руках. На краю стола лежит раскрытый журнал посетителей."
        }

        self.locations = {
            "место_преступления": {
                "desc": "Кабинет главного инженера квантовой лаборатории. На полу лежит тело доктора Радова.\nНа столе разбросаны документы, на стене висит сейф. Из окна виден внутренний двор.",
                "objects": ["труп", "чашка", "документы", "сейф", "окно"]
            },
            "офис_директора": {
                "desc": "Роскошный кабинет с панорамными окнами. Директор Вайс стоит у стекла спиной к двери и громогласно распекает топ-менеджмент по гарнитуре, требуя немедленной реструктуризации облигационного портфеля и блокировки инсайдерского слива котировок.",
                "objects": ["директор", "сейф_вайса", "стол"]
            },
            "серверная": {
                "desc": "Помещение с гудящими стойками серверов. Здесь дежурит системный техник Лиам. Доступ к терминалу заблокирован.",
                "objects": ["техник", "терминал", "журнал_доступа"]
            },
            "приемная": {
                "desc": "Светлый холл перед кабинетами. За стойкой сидит секретарь Эмили, она явно напугана, а прямо у неё под носом на краю стола белеет смятая записка с цифрами.",
                "objects": ["секретарь", "журнал_посетителей"]
            }
        }

        self._orig_descs = {k: v["desc"] for k, v in self.locations.items()}

    def print_slow(self, text, delay=0.01):
        for char in text:
            sys.stdout.write(char)
            sys.stdout.flush()
            time.sleep(delay)
        print()

    def beep(self):
        sys.stdout.write('\a')
        sys.stdout.flush()

    def _save_bit_catalog(self):
        locs = ["место_преступления", "офис_директора", "серверная", "приемная"]
        inv_items = [
            "код_от_сейфа", "записка", "флешка_вайса", "смарт_часы",
            "ампула_противоядия", "чертежи_омега", "селфи_вайса", "парик_вайса", "серый_ворс"]
        clues = [
            "цианид", "серый_ворс", "визит_лиама", "способ_убийства",
            "любовное_письмо", "запись_камер", "документы_радова", "флешка_расшифрована",
            "мнение_секретарь_о_радове", "мнение_директор_о_радове", "мнение_техник_о_радове",
            "мнение_секретарь_о_директор", "мнение_секретарь_о_техник",
            "мнение_директор_о_секретарь", "мнение_директор_о_техник",
            "мнение_техник_о_секретарь", "мнение_техник_о_директор", "журнал_доступа"]
        flags = [
            "camera_branch_active", "camera_restored", "camera_unlocked",
            "secret_code_unlocked", "bribed_by_liam", "emily_note_discussed",
            "antidote_used", "safe_opened", "emily_calmed"
        ]
        achs = [
            "💀 Кофеиновый маньяк (Выпить кофе 5 или более раз за дело)",
            "💀 Спидраннер (Умереть на первом же ходу)",
            "💾 Горе-хакер (Провалить взлом камер)",
            "🧩 Параноик (Изучить один и тот же объект 3 раза подряд)",
            "💉 Вторая жизнь (Выжить после вдоха цианида с помощью антидота)",
            "💇 Папарацци квантового уровня (Вскрыть биометрический сейф Вайса по селфи и найти его парик)",
            "💾 Взломщик архивов (Восстановить удалённые данные с флешки Вайса)",
            "🎭 Некромант (Попытаться провести допрос мертвеца)",
            "👑 Гроссмейстер теней (Кинуть Лиама на взятку, анонимно сдать его копам и уехать в закат с Эмили и флешкой «Омега»)",
            "🌅 Сердцеед в плаще (Доказать невиновность Эмили, раскрыть дело и уехать с ней в закат)",
            "🐍 Холодный расчёт (Подставить Эмили в суде после взятки Лиама)",
            "🗡 Цена недоверия (Быть преданным Лиамом после сделки при низком доверии)",
            "⛓ Чистая совесть и верное сердце (Раскаяться перед Эмили, отсидеть срок и начать с ней новую жизнь)",
            "🗡 Цена предательства (Потерять все счета и погибнуть от руки Лиама после взятки)",
            "🚓 Пойман с поличным (Нарушить сделку с Лиамом в суде)",
            "👁 Всевидящее око (Открыть секретную концовку)",
            "⚖ Жертва бюрократии (Арест за клевету и нехватку улик)",
            "🏆 Шерлок (Идеальный финал без использования камер)",
            "💌 Жертва романтики (Попасться на ложную улику-обманку)",
            "🤡 Профан (Задать более 4 глупых вопросов на допросе)",
            "🚫 Чистые руки (Завершить игру, не взяв ни одного физического предмета)",
            "🚬 Тяжелый курильщик (Выкурить всю пачку сигарет за одно расследование)",
            "🔴 Любопытная Варвара (Нажать красную тревожную кнопку прямо перед носом у охраны)",
        ]
        return locs, inv_items, clues, flags, achs

    @staticmethod
    def _b58_encode(data: bytes) -> str:
        alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        num = int.from_bytes(data, "big")
        res = []
        while num > 0:
            num, rem = divmod(num, 58)
            res.append(alphabet[rem])
        for b in data:
            if b == 0:
                res.append(alphabet[0])
            else:
                break
        return "".join(reversed(res))

    @staticmethod
    def _b58_decode(text: str) -> bytes:
        alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        num = 0
        for ch in text:
            idx = alphabet.find(ch)
            if idx == -1:
                raise ValueError(f"Недопустимый символ в коде: {ch}")
            num = num * 58 + idx
        res = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
        pad = 0
        for ch in text:
            if ch == alphabet[0]:
                pad += 1
            else:
                break
        return b"\x00" * pad + res

    def generate_save_code(self):
        try:
            locs, inv_items, clues, flags, achs = self._save_bit_catalog()
            loc_idx = locs.index(self.current_location) if self.current_location in locs else 0

            bits = 0
            bit_pos = 0
            for it in inv_items:
                if it in self.inventory:
                    bits |= (1 << bit_pos)
                bit_pos += 1
            for cl in clues:
                if cl in self.discovered_clues:
                    bits |= (1 << bit_pos)
                bit_pos += 1
            for fl in flags:
                if bool(getattr(self, fl, False)):
                    bits |= (1 << bit_pos)
                bit_pos += 1
            for ac in achs:
                if ac in self.achievements:
                    bits |= (1 << bit_pos)
                bit_pos += 1

            t_sec = max(0, min(15, int(self.trust.get("секретарь", 2)) + 5))
            t_dir = max(0, min(15, int(self.trust.get("директор", 2)) + 5))
            t_tech = max(0, min(15, int(self.trust.get("техник", 2)) + 5))
            turns_v = min(4095, max(0, int(self.turns)))
            bad_q = min(31, max(0, int(self.asked_bad_questions)))
            cof = min(15, max(0, int(self.coffee_drunk)))
            smk = min(15, max(0, int(self.smoke_breaks)))
            saf = min(15, max(0, int(self.safe_inspections)))

            packed = 3
            packed |= (loc_idx & 0x07) << 2
            packed |= (t_sec & 0x0F) << 5
            packed |= (t_dir & 0x0F) << 9
            packed |= (t_tech & 0x0F) << 13
            packed |= (cof & 0x0F) << 17
            packed |= (smk & 0x0F) << 21
            packed |= (saf & 0x0F) << 25
            packed |= (bad_q & 0x1F) << 29
            packed |= (turns_v & 0x0FFF) << 34
            packed |= bits << 46

            header = packed.to_bytes(14, "big")

            extra = {}
            extra_inv = sorted(self.inventory - set(inv_items))
            extra_clues = sorted(self.discovered_clues - set(clues))
            extra_achs = sorted(self.achievements - set(achs))
            if extra_inv:
                extra["i"] = extra_inv
            if extra_clues:
                extra["c"] = extra_clues
            if extra_achs:
                extra["a"] = extra_achs
            if self.current_location not in locs:
                extra["l"] = self.current_location
            bribe_src = sorted(getattr(self, "liam_bribe_sources", set()))
            if bribe_src:
                extra["b"] = bribe_src

            if extra:
                raw_extra = zlib.compress(json.dumps(extra, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)
                payload = header + raw_extra
            else:
                payload = header

            crc8 = zlib.crc32(payload) & 0xFF
            full_bytes = bytes([crc8]) + payload
            b58 = self._b58_encode(full_bytes)
            formatted_code = "RADV-" + "-".join(b58[i:i + 5] for i in range(0, len(b58), 5))

            print()
            print("💾 [ИГРА СОХРАНЕНА — УЛЬТРАКОМПАКТНЫЙ ПАРОЛЬ]")
            print(f"Ваш код сохранения ({len(b58)} симв.): {formatted_code}")
            print("Важно: при ручном вводе учитывайте заглавные и строчные буквы.")
            ans = input("📋 Скопировать код сохранения в буфер обмена? (да/нет): ").strip().lower()
            if ans in ("да", "д", "yes", "y", "+"):
                copied = False
                try:
                    import tkinter as tk
                    if not _smart_copy_to_clipboard(formatted_code): raise RuntimeError("No clipboard")
                    copied = True
                except Exception:
                    pass
                if not copied:
                    try:
                        import subprocess
                        subprocess.run(["termux-clipboard-set"], input=formatted_code.encode("utf-8"), check=True)
                        copied = True
                    except Exception:
                        pass
                if copied:
                    print("✅ Код сохранения скопирован в буфер обмена!")
                else:
                    print("⚠ Автоматический доступ к буферу обмена недоступен — скопируйте код выше вручную.")
        except Exception as e:
            print(f"❌ Ошибка генерации сохранения: {e}")

    def load_save_code(self):
        print("\n⏳ [ЗАГРУЗКА ИГРЫ]")
        raw_input = input("Введите код сохранения (RADV-XXXXX-... или старый SAVE-...): ").strip()
        try:
            if raw_input.upper().startswith("RADV-"):
                clean_str = raw_input[5:].replace("-", "").replace(" ", "")
                locs, inv_items, clues, flags, achs = self._save_bit_catalog()

                is_v2_base32 = False
                if clean_str.isupper() and len(clean_str) >= 24:
                    try:
                        pad = (8 - len(clean_str) % 8) % 8
                        test_bytes = base64.b32decode(clean_str + "=" * pad)
                        if len(test_bytes) >= 15 and test_bytes[2] == 2:
                            is_v2_base32 = True
                            full_bytes = test_bytes
                    except Exception:
                        pass

                if is_v2_base32:
                    saved_crc = int.from_bytes(full_bytes[:2], "big")
                    payload = full_bytes[2:]
                    if (zlib.crc32(payload) & 0xFFFF) != saved_crc:
                        print("❌ Ошибка контрольной суммы! Проверьте, нет ли опечатки в коде.")
                        return
                    header = payload[:15]
                    loc_idx = (header[1] >> 4) & 0x0F
                    self.current_location = locs[loc_idx] if loc_idx < len(locs) else locs[0]
                    self.trust["секретарь"] = (header[1] & 0x0F) - 5
                    self.trust["директор"] = ((header[2] >> 4) & 0x0F) - 5
                    self.trust["техник"] = (header[2] & 0x0F) - 5
                    self.coffee_drunk = (header[3] >> 4) & 0x0F
                    self.smoke_breaks = header[3] & 0x0F
                    self.safe_inspections = (header[4] >> 4) & 0x0F
                    self.asked_bad_questions = header[4] & 0x0F
                    self.turns = (header[5] << 8) | header[6]
                    bits = int.from_bytes(header[7:15], "big")
                    extra_offset = 15
                else:
                    full_bytes = self._b58_decode(clean_str)
                    if len(full_bytes) < 14:
                        print("❌ Код повреждён или слишком короткий.")
                        return
                    saved_crc8 = full_bytes[0]
                    payload = full_bytes[1:]
                    if (zlib.crc32(payload) & 0xFF) != saved_crc8:
                        print("❌ Ошибка контрольной суммы! Проверьте регистр букв и нет ли опечатки.")
                        return
                    hdr_len = 13 if (len(payload) == 13 or (len(payload) > 13 and payload[13] == 0x78)) else 14
                    packed = int.from_bytes(payload[:hdr_len], "big")
                    ver = packed & 0x03
                    if ver != 3:
                        print("❌ Неподдерживаемая версия кода сохранения.")
                        return
                    loc_idx = (packed >> 2) & 0x07
                    self.current_location = locs[loc_idx] if loc_idx < len(locs) else locs[0]
                    self.trust["секретарь"] = ((packed >> 5) & 0x0F) - 5
                    self.trust["директор"] = ((packed >> 9) & 0x0F) - 5
                    self.trust["техник"] = ((packed >> 13) & 0x0F) - 5
                    self.coffee_drunk = (packed >> 17) & 0x0F
                    self.smoke_breaks = (packed >> 21) & 0x0F
                    self.safe_inspections = (packed >> 25) & 0x0F
                    self.asked_bad_questions = (packed >> 29) & 0x1F
                    self.turns = (packed >> 34) & 0x0FFF
                    bits = packed >> 46
                    extra_offset = hdr_len

                bit_pos = 0
                new_inv = set()
                for it in inv_items:
                    if (bits >> bit_pos) & 1:
                        new_inv.add(it)
                    bit_pos += 1
                new_clues = set()
                for cl in clues:
                    if (bits >> bit_pos) & 1:
                        new_clues.add(cl)
                    bit_pos += 1
                for fl in flags:
                    setattr(self, fl, bool((bits >> bit_pos) & 1))
                    bit_pos += 1

                new_achs = set()
                for ac in achs:
                    if (bits >> bit_pos) & 1:
                        new_achs.add(ac)
                    bit_pos += 1
                self.achievements = new_achs
                self.liam_bribe_sources = set()

                if len(payload) > extra_offset:
                    extra = json.loads(zlib.decompress(payload[extra_offset:]).decode("utf-8"))
                    new_inv.update(extra.get("i", []))
                    new_clues.update(extra.get("c", []))
                    self.achievements.update(extra.get("a", []))
                    if "l" in extra:
                        self.current_location = extra["l"]
                    if "b" in extra:
                        self.liam_bribe_sources = set(extra["b"])
                    if "d" in extra:
                        for k, v in extra["d"].items():
                            if k in self.locations:
                                self.locations[k]["desc"] = v

                self.inventory = new_inv
                self.discovered_clues = new_clues
                if "записка" in self.inventory or "код_от_сейфа" in self.inventory:
                    self.emily_note_discussed = True
                if getattr(self, "emily_calmed", False):
                    self.locations["приемная"]["desc"] = "Светлый холл перед кабинетами. За стойкой сидит секретарь Эмили — после разговора с вами она успокоилась и держится гораздо увереннее."
                    if hasattr(self, "_orig_descs"):
                        self._orig_descs["приемная"] = self.locations["приемная"]["desc"]
                print("✅ Игра успешно загружена из компактного кода!")
                print(self.locations[self.current_location]["desc"])
                return

            code_input = raw_input.upper()
            if not code_input.startswith("SAVE-"):
                print("❌ Неверный формат кода. Код должен начинаться с 'RADV-' (или 'SAVE-').")
                return
            clean_b64 = code_input.replace("SAVE-", "").replace("-", "")
            missing_padding = len(clean_b64) % 4
            if missing_padding:
                clean_b64 += "=" * (4 - missing_padding)
            decoded_bytes = base64.b64decode(clean_b64)
            decoded_str = decoded_bytes.decode('utf-8')
            parts = decoded_str.split("|")
            if len(parts) < 15:
                print("❌ Код поврежден или принадлежит старой версии игры.")
                return
            self.current_location = parts[0]
            self.inventory = set(parts[1].split(",")) if parts[1] else set()
            self.discovered_clues = set(parts[2].split(",")) if parts[2] else set()
            self.turns = int(parts[3])
            trust_parts = parts[4].split(",")
            self.trust["секретарь"] = int(trust_parts[0])
            self.trust["директор"] = int(trust_parts[1])
            self.trust["техник"] = int(trust_parts[2])
            self.camera_branch_active = bool(int(parts[5]))
            self.camera_restored = bool(int(parts[6]))
            self.camera_unlocked = bool(int(parts[7]))
            self.achievements = set(parts[8].split(",")) if parts[8] else set()
            self.asked_bad_questions = int(parts[9])
            self.secret_code_unlocked = bool(int(parts[10]))
            self.coffee_drunk = int(parts[11])
            self.smoke_breaks = int(parts[12])
            self.safe_inspections = int(parts[13])
            if len(parts) >= 15:
                try:
                    custom_descs = json.loads(parts[14])
                    for k, v in custom_descs.items():
                        if k in self.locations:
                            self.locations[k]["desc"] = v
                except Exception:
                    pass
            self.bribed_by_liam = bool(int(parts[15])) if len(parts) >= 16 and parts[15].isdigit() else False
            self.antidote_used = (
                "ампула_противоядия" not in self.inventory
                and any("Вторая жизнь" in a for a in self.achievements)
            )
            if "записка" in self.inventory or "код_от_сейфа" in self.inventory:
                self.emily_note_discussed = True
            if getattr(self, "bribed_by_liam", False):
                self.liam_bribe_sources = {"часы", "камеры"}
            self.antidote_used = (
                "ампула_противоядия" not in self.inventory
                and any("Вторая жизнь" in a for a in self.achievements)
            )
            if "записка" in self.inventory or "код_от_сейфа" in self.inventory:
                self.emily_note_discussed = True
            if getattr(self, "bribed_by_liam", False):
                self.liam_bribe_sources = {"часы", "камеры"}
            self.antidote_used = (
                "ампула_противоядия" not in self.inventory
                and any("Вторая жизнь" in a for a in self.achievements)
            )
            print("\n✅ ПРОГРЕСС УСПЕШНО ВОССТАНОВЛЕН!")
            print(self.locations[self.current_location]["desc"])
            self.show_available_paths()
        except Exception as e:
            print(f"❌ Критическая ошибка при дешифровке кода: {e}")

    def show_help(self):
        print("\n[ДОСТУПНЫЕ КОМАНДЫ СЛЕДОВАТЕЛЯ]:")
        print("  осмотреться                  - изучить текущую локацию")
        print("  идти [название_локации]      - перейти в другое место")
        print("  осмотреть [предмет]          - детально изучить объект/улику")
        print("  взять [предмет]              - положить улику в инвентарь")
        print("  спросить [кого] про [улику]  - провести допрос подозреваемого")
        print("  блокнот                      - открыть досье и статус доверия")
        print("  инвентарь                    - посмотреть собранные улики")
        print("  сохранить                    - сгенерировать код сохранения")
        print("  загрузить                    - загрузить прогресс по коду")
        print("  обвинить                     - выдвинуть финальное обвинение")
        print("  выход                        - завершить игру\n")
        if self.secret_code_unlocked:
            print("  [секретные]: кофе, покурить, читкод, комбо, интуиция, увести эмили в закат")

    def show_notebook(self):
        print("\n=== 📓 БЛОКНОТ ДЕТЕКТИВА ===")
        print(f"Ход расследования: {self.turns}")
        if self.camera_branch_active and not self.camera_unlocked:
            cam_status = "БЛОКИРОВКА ВСЕХ СИСТЕМ (АКТИВНА)"
        elif self.camera_restored:
            cam_status = "Запись восстановлена, двери разблокированы"
        elif self.camera_unlocked:
            cam_status = "ПРОВАЛЕНО (Жёсткий диск заблокирован, двери открыты)"
        else:
            cam_status = "Доступна для взлома"
        print(f"Статус ветки камер: {cam_status}")
        print("\n[ПОДОЗРЕВАЕМЫЕ И УРОВЕНЬ ДОВЕРИЯ]:")
        for person, val in self.trust.items():
            status = "Доверяет" if val > 1 else ("Подозрителен" if val == 1 else "ОТКАЗЫВАЕТСЯ ГОВОРИТЬ")
            print(f" 👤 {person.capitalize()}: Доверие {val}/3 ({status})")
        print("\n[ИЗВЕСТНЫЕ УЛИКИ]:")
        if self.discovered_clues:
            for clue in sorted(self.discovered_clues):
                print(f"  • {self.format_item(clue)}")
        else:
            print("  Нет значимых улик")
        print("=============================")

    def change_location(self, target):
        if self.camera_branch_active and not self.camera_unlocked:
            self.beep()
            print("❌ ДОСТУП ОГРАНИЧЕН: Вы запустили протокол дешифровки камер. Терминал заблокировал двери серверной. Вы не можете уйти, пока не завершите процесс!")
            return
        if isinstance(target, list):
            target = "_".join(target)
        target = target.lower().strip().replace(" ", "_")
        if target in self.locations:
            self.current_location = target
            self.print_slow(f"\nВы перешли в локацию: {target.upper().replace('_', ' ')}")
            print(self.locations[target]["desc"])
        else:
            print("❌ Такого места нет на карте лаборатории.")
    def death_scene(self, reason):
        self.beep()
        print("\n☠" + "!" * 40 + " КРАХ СЛЕДСТВИЯ " + "!" * 40 + "☠")
        if reason == "цианид":
            self.print_slow("СЛУЧАЙ 1: Вы решили понюхать губы трупа слишком близко, чтобы распознать запах.\nКонцентрированные пары кристаллического цианида мгновенно парализуют ваше дыхание. Вы падаете рядом с жертвой.")
        elif reason == "сейф_ловушка":
            self.print_slow("СЛУЧАЙ 2: Вы попытались отжать дверцу сейфа лабораторным инструментом, но сорвали скрытый датчик вскрытия.\nСработала протокольная система защиты носителей проекта «Омега»: двери кабинета мгновенно заблокировались, а внутри сейфа сработал пиропатрон с капсулой нервно-паралитического газа для ликвидации шпионов на месте. Через пять секунд всё было кончено.")
        elif reason == "ток":
            self.print_slow("СЛУЧАЙ 3: Вы начали хаотично выдергивать силовые кабели из главного сервера без диэлектрических перчаток.\nРазряд в 10 000 Вольт превращает детективный жетон и вас в горстку пепла.")
        elif reason == "окно_падение":
            self.print_slow("СЛУЧАЙ 4: Вы слишком сильно высунулись из окна, пытаясь рассмотреть двор в темноте.\nСтарая оконная рама ломается, и вы летите вниз с 4-го этажа на бетонные плиты.")
        elif reason == "яд_ампула":
            self.print_slow("СЛУЧАЙ 5: Вы решили лизнуть остатки жидкости из ампулы на столе директора, чтобы проверить её состав.\nЭто был неразбавленный концентрат токсина группы Ц. Смерть наступила через 3 секунды.")
        elif reason == "охрана_вайса":
            self.print_slow("СЛУЧАЙ 6: Вы довели уровень доверия директора Вайса до нуля и взбесили его.\nВайс молча нажимает тревожную кнопку под столом. В кабинет врывается личная охрана. Вас ликвидируют как опасного психопата.")
        elif reason == "истерика_эмили":
            self.print_slow("СЛУЧАЙ 7: Вы загнали испуганную Эмили в угол и начали угрожать ей тюрьмой. В панике она выхватывает\nиз кармана промышленный канцелярский резак и в оборонительном исступлении перерезает вам сонную артерию.")
        elif reason == "кофеин":
            self.print_slow("СЛУЧАЙ 8: Ваше сердце начинает бешено колотиться в груди. Звуки вокруг превращаются в невыносимый нарастающий гул.\nГлаза застилает темная пелена, дыхание перехватывает. Вы совершаете хаотичный вздох, хватаясь за грудную клетку,\nи замертво падаете на пол от мгновенной остановки сердца, спровоцированной передозировкой квантового стимулятора в кофе.")
            self.achievements.add("💀 Кофеиновый маньяк (Выпить кофе 5 или более раз за дело)")
        elif reason == "цианид_чашка":
            self.print_slow("СЛУЧАЙ 9: Вы наклонились слишком близко к опрокинутой чашке, чтобы принюхаться к остаткам чая на дне.\nНерастворённые кристаллы цианида мгновенно испарили смертельную дозу газа — дыхание оборвалось за секунду, и вы рухнули рядом с телом Радова.")
        if self.turns <= 1:
            self.achievements.add("💀 Спидраннер (Умереть на первом же ходу)")
        print("\n" + "=" * 50)
        print("💥 ВЫ ПОГИБЛИ ПРИ ИСПОЛНЕНИИ ОБЯЗАННОСТЕЙ.")
        self.show_end_screen()

    def _run_green_decryption_bar(self, duration=23.0):
        GREEN = "\033[92m"
        RESET = "\033[0m"
        steps = 23
        step_delay = duration / steps
        print(f"\n{GREEN}🔓 [ЧАСТОТА ПОДОБРАНА! ДЕШИФРОВКА ВИДЕОПОТОКА...]{RESET}")
        for i in range(steps + 1):
            percent = int(i * 100 / steps)
            filled = int(16 * percent / 100)
            bar = "#" * filled + "-" * (16 - filled)
            sys.stdout.write(f"\r\033[2K{GREEN}[{bar}] {percent:3d}% | Восстановление...{RESET}")
            sys.stdout.flush()
            if i < steps:
                time.sleep(step_delay)
        print(f"\n{GREEN}✅ [100%] Дешифровка завершена!{RESET}\n")

    def hack_cameras(self):
        print("\n⚡ [ВЗЛОМ СИСТЕМЫ ВИДЕОНАБЛЮДЕНИЯ]")
        print("Для дешифровки стертого потока камер необходимо откалибровать частоту квантового ядра.")
        print("Вам нужно угадать системную частоту (число от 1 до 50) за 6 попыток. Система выдает подсказки: ВЫШЕ/НИЖЕ.")
        secret_number = random.randint(1, 50)
        attempts = 6
        while attempts > 0:
            try:
                guess = int(input(f"⚙ Введите частоту (Осталось попыток: {attempts}): "))
                if guess == secret_number:
                    self.beep()
                    self._run_green_decryption_bar(23.0)
                    print("✅ ЧАСТОТА ПОЙМАНА! Видеопоток успешно восстановлен и сохранён в архиве терминала.")
                    print("🔓 Двери серверной автоматически разблокированы. Чтобы просмотреть запись, введите 'осмотреть запись' или выберите пункт 2 в терминале.")
                    self.camera_restored = True
                    self.camera_unlocked = True
                    return
                elif guess < secret_number:
                    print("🔼 Сигнал слишком слабый. Частота должна быть ВЫШЕ.")
                else:
                    print("🔽 Сигнал перегружен. Частота должна быть НИЖЕ.")
                attempts -= 1
            except ValueError:
                print("Введите корректное число!")

        self.beep()
        print("❌ ОШИБКА: Система безопасности обнаружила подбор частоты и навсегда заблокировала жесткий диск с видеозаписью.")
        print("🔓 Аварийный протокол снял блокировку с дверей серверной. Вы можете выйти, но видеозапись утеряна.")
        self.achievements.add("💾 Горе-хакер (Провалить взлом камер)")
        self.camera_unlocked = True
    def watch_camera_recording(self):
        if not self.camera_restored:
            print("❌ Видеозапись с камер коридора ещё не восстановлена (используйте терминал в серверной).")
            return
        print("📹 Воспроизведение восстановленной записи камер коридора (21:58)...")
        print("   На экране чётко видно, как системный техник ЛИАМ оглядывается по сторонам у двери лаборатории и прячет в карман пустую ампулу из-под цианида!")
        if "запись_камер" not in self.discovered_clues:
            self.discovered_clues.add("запись_камер")
            print("📝 [Улика добавлена в блокнот: запись_камер]")
        if not getattr(self, "liam_bribe_offered", False) and not self.bribed_by_liam:
            self.liam_bribe_offered = True
            self.offer_liam_bribe(source="камеры")

    def examine_object(self, obj):
        if isinstance(obj, list):
            obj = "_".join(obj)
        obj = obj.lower().strip()
        self.turns += 1

        clue_descriptions = {
            "цианид": "🧪 Цианид: На губах Радова остался характерный горько-миндальный запах. Классический яд.",
            "серый_ворс": "🧵 Серый ворс: Синтетическая ткань технического комбинезона. Такие носят только сотрудники серверной.",
            "документы_радова": "📄 Документы Радова: Графики квантовых сцеплений. Радов работал допоздна, что-то его тревожило.",
            "чертежи_омега": "📐 Чертежи проекта «Омега»: Секретные схемы квантового вычислительного ядра стоимостью в десятки миллионов долларов. Именно за ними охотились конкуренты.",
            "визит_лиама": "📋 Журнал посетителей: В 21:30 в кабинет Радова заходил директор Вайс, а в 21:50 — техник Лиам.",
            "журнал_доступа": "📋 Журнал доступа серверной: Карта техника Лиама открывала серверную в 21:55 и 22:03 — сразу после смерти Радова.",
            "любовное_письмо": "💌 Любовное письмо: Эмили умоляет Вайса 'избавиться от давления Радова'. Похоже на мотив.",
            "способ_убийства": "⌚ Смарт-часы Радова: Зафиксировали остановку сердца в 22:01 после дистанционного разряда тока через ремешок — Лиам добил уже отравленного цианидом Радова, чтобы тот не успел нажать тревожную кнопку и чтобы выдать смерть за замыкание.",
            "запись_камер": "📹 Запись камер: Восстановленный видеопоток (21:58). Лиам прячет пустую ампулу от цианида у кабинета Радова — за три минуты до того, как дистанционно добил его разрядом через смарт-часы.",
            "записка": "📝 Записка: 'Код от сейфа в кабинете Р.: 884129'. Записана Эмили по просьбе директора Вайса и в спешке обронена на стойке ресепшена.",
            "флешка_вайса": (
                "💾 Флешка Вайса [РАСШИФРОВАНА]: Полный архив корпорации! Восстановлены уничтоженные чертежи проекта «Омега», секретные разработки на миллионы долларов и черновик подставы Эмили."
                if "флешка_расшифрована" in self.discovered_clues
                else "💾 Флешка Вайса: Пустая. Кто-то стёр все данные. Возможно, терминал в серверной сможет восстановить сектора?"
            ),
            "флешка_расшифрована": "💾 Расшифрованный архив флешки Вайса: Полная база корпорации, уничтоженные чертежи проекта «Омега» (огромные деньги!) и компромат Вайса, которым он шантажировал Эмили.",
            "смарт_часы": "⌚ Смарт-часы: Устройство Радова. Требует подключения к терминалу в серверной.",
            "ампула_противоядия": "💉 Ампула: 'Противоядие от токсинов группы Ц'. Лежит в столе директора. Зачем?",
            "код_от_сейфа": "🔢 Код от сейфа: '884129'. Шесть цифр. Открывает сейф в кабинете Радова.",
            "селфи_вайса": "🤳 Селфи с директором Вайсом: Вы с широкой улыбкой и ошарашенный Вайс с широко распахнутым глазом на переднем плане.",
            "парик_вайса": "💇 Элитный парик Вайса (оттенок «Платиновый шатен»): Сшит на заказ в Милане с силиконовой имитацией линии роста волос. Главный секрет шевелюры директора.",
        }
        known_all = self.discovered_clues | self.inventory
        if obj in clue_descriptions and (obj in known_all or (obj == "журнал_доступа" and self.current_location == "серверная")):
            print(clue_descriptions[obj])
            if obj == "журнал_доступа" and "журнал_доступа" not in self.discovered_clues:
                self.discovered_clues.add("журнал_доступа")
                print(f"📝 [Улика добавлена в блокнот: {self.format_item('журнал_доступа')}]")
            return

        if obj == self.last_examined_obj:
            self.consecutive_inspections += 1
        else:
            self.last_examined_obj = obj
            self.consecutive_inspections = 1

        if self.consecutive_inspections >= 3:
            self.achievements.add("🧩 Параноик (Изучить один и тот же объект 3 раза подряд)")

        if obj == "окно" and self.current_location == "место_преступления":
            if self.turns > 4:
                print("🚪 Окно: Стекло целое. Из-за сквозняка мелкий серый ворс, который лежал на подоконнике, бесследно сдуло во двор. Улика потеряна!")
            else:
                print("🚪 Окно: Стекло целое. На подоконнике обнаружен мелкий серый ворс от технической ткани.")
                self.discovered_clues.add("серый_ворс")
            choice = input("Высунуться в окно, чтобы подробнее осмотреть карниз? (да / нет): ").strip().lower()
            if choice == "да":
                self.death_scene("окно_падение")
            return

        if self.current_location == "место_преступления":
            if obj == "труп":
                print("🔬 Осмотр тела доктора Радова: Лицо синюшное.")
                self.discovered_clues.add("цианид")
                choice = input("Принюхаться поближе к губам погибшего? (да / нет): ").strip().lower()
                if choice == "да":
                    if "ампула_противоядия" in self.inventory:
                        self.beep()
                        print("🤢 Вы вдохнули резкий запах горького миндаля — в глазах мгновенно потемнело, горло свело спазмом!")
                        print("💉 В последний миг вы выхватываете из кармана ампулу из стола директора и вкалываете антидот!")
                        print("😮💨 Дыхание выравнивается. Противоядие спасло вам жизнь, но ампула полностью израсходована.")
                        self.inventory.remove("ампула_противоядия")
                        self.antidote_used = True
                        self.achievements.add("💉 Вторая жизнь (Выжить после вдоха цианида с помощью антидота)")
                    else:
                        self.death_scene("цианид")
            elif obj == "сейф":
                self.safe_inspections += 1
                if "флешка_вайса" in self.inventory or "флешка_расшифрована" in self.discovered_clues:
                    print("🔓 Сейф уже открыт и пуст — флешку Вайса вы оттуда уже забрали.")
                elif getattr(self, "safe_opened", False):
                    print("🔓 Сейф уже открыт — внутри лежит флешка Вайса (введите 'взять флешку').")
                else:
                    print("🔒 Сейф заперт на электронный кодовый замок (требуется 6 цифр).")
                    if "код_от_сейфа" in self.inventory:
                        print("💡 Подсказка: в вашем инвентаре есть записка секретаря с кодом (проверьте через 'инвентарь').")
                    pin = input("🔢 Введите 6-значный код (или 'нет' для отмены): ").strip()
                    if pin == "884129":
                        self.beep()
                        self.safe_opened = True
                        print("✅ КОД ПРИНЯТ! Замок щелкнул, дверца сейфа открылась. Внутри лежит флешка Вайса! (Введите 'взять флешку', чтобы забрать её).")
                    elif pin.isdigit():
                        self.beep()
                        print("❌ НЕВЕРНЫЙ КОД! На панели мигнул красный индикатор тревоги.")
                        choice = input("Попробовать отжать дверцу сейфа лабораторным инструментом? (да / нет): ").strip().lower()
                        if choice == "да":
                            self.death_scene("сейф_ловушка")
                    else:
                        choice = input("Кода нет. Попробовать отжать дверцу сейфа лабораторным инструментом? (да / нет): ").strip().lower()
                        if choice == "да":
                            self.death_scene("сейф_ловушка")
            elif obj == "чашка":
                print("🍵 Осмотр опрокинутой чашки: На полу у терминала лежит разбитая по краю керамическая чашка с бурыми разводами недопитого чёрного чая. На стенках видны мелкие белёсые кристаллы.")
                self.discovered_clues.add("цианид")
                choice = input("Принюхаться поближе к остаткам чая на дне? (да / нет): ").strip().lower()
                if choice == "да":
                    if "ампула_противоядия" in self.inventory:
                        self.beep()
                        print("🤢 Вы вдохнули едкий запах горького миндаля от донного осадка — горло мгновенно перехватило спазмом!")
                        print("💉 В последний миг вы выхватываете из кармана ампулу из стола директора и вкалываете антидот!")
                        print("😮💨 Дыхание выравнивается. Противоядие спасло вам жизнь, но ампула полностью израсходована.")
                        self.inventory.remove("ампула_противоядия")
                        self.antidote_used = True
                        self.achievements.add("💉 Вторая жизнь (Выжить после вдоха цианида с помощью антидота)")
                    else:
                        self.death_scene("цианид_чашка")
            elif obj == "документы":
                print("📄 Документы: Графики квантовых сцеплений. Ничего криминального, но Радов явно работал допоздна.")
                self.discovered_clues.add("документы_радова")
            else:
                print("Объект не найден.")
        elif self.current_location == "офис_директора":
            if obj == "стол":
                print("📦 Стол директора: Среди документов лежит 'Любовное письмо секретаря Эмили к господину Вайсу'.\nВ тексте она умоляет его 'избавиться от давления Радова'. Выглядит как жесткий мотив!")
                self.discovered_clues.add("любовное_письмо")
                print("Также в дальнем углу лежит ампула с надписью: 'Противоядие от токсинов группы Ц'. (Можно забрать командой 'взять ампулу').")
                choice = input("Попробовать жидкость из ампулы на вкус? (да / нет): ").strip().lower()
                if choice == "да":
                    self.death_scene("яд_ампула")
            elif obj == "директор":
                if self.trust["директор"] <= 0:
                    self.death_scene("охрана_вайса")
                else:
                    print("👨 Директор Вайс стоит спиной к комнате у панорамного окна, яростно жестикулируя и отчитывая совет директоров в беспроводную гарнитуру про EBITDA и котировки. Он в дорогом кашемировом костюме, но присмотревшись, вы замечаете неестественно идеальную линию волос и красный маячок тревожной кнопки охраны на краю стола. В углу кабинета поблёскивает его личный биометрический сейф.")
            elif obj in ["сейф_вайса", "сейф"]:
                if "парик_вайса" in self.inventory:
                    print("🔓 Сейф директора Вайса уже вскрыт — внутри пусто, запасной парик уже приобщён к делу.")
                elif "селфи_вайса" in self.inventory:
                    self.beep()
                    print("🤳 Пока Вайс надрывается у окна про диверсификацию венчурных траншей и за собственным криком ничего не слышит, вы спокойно подходите к углу, увеличиваете на экране смартфона его глаз с селфи и подносите к биометрическому сканеру...")
                    print("✅ ПИК! 'Доступ разрешён. Добро пожаловать, господин директор!' — массивная титановая дверца со шипением распахивается!")
                    print("🎁 Внутри под тремя уровнями защиты на бархатной подушечке лежит... запасной элитный ПАРИК директора Вайса (оттенок «Платиновый шатен») и расчёска для укладки!")
                    self.inventory.add("парик_вайса")
                    self.achievements.add("💇 Папарацци квантового уровня (Вскрыть биометрический сейф Вайса по селфи и найти его парик)")
                else:
                    print("🔒 Личный сейф директора Вайса с биометрическим замком. Без скана сетчатки его не открыть.")
            elif obj in ["любовное_письмо", "письмо"]:
                if "любовное_письмо" in self.discovered_clues or "любовное_письмо" in self.inventory:
                    print("💌 Любовное письмо Эмили к Вайсу: написанное на фирменном бланке неровным почерком признание, где она просит директора защитить её и 'убрать давление со стороны Радова'. (Можно забрать командой 'взять письмо').")
                else:
                    print("Сначала осмотрите рабочий стол директора Вайса.")
            elif obj in ["тревожная_кнопка", "кнопка", "маячок"]:
                print("🔴 Красный маячок тревожной кнопки охраны на краю стола директора Вайса. Похоже, она полностью исправна (можно рискнуть и ввести 'нажать кнопку').")
            else:
                print("Объект не найден.")
        elif self.current_location == "серверная":
            if obj == "терминал":
                if self.camera_branch_active and not self.camera_unlocked:
                    print("Вы уже работаете с терминалом камер.")
                    return
                print("🖥 Терминал управления. Доступны три опции:")
                print("1. Подключить внешнее устройство доктора Радова.")
                print("2. Запустить глубокое восстановление стертых камер коридора (ВНИМАНИЕ: это временно заблокирует двери до завершения!)")
                print("3. Подключить флешку Вайса и восстановить стёртые сектора.")
                choice = input("Выберите вариант (1 / 2 / 3): ").strip()
                if choice == "1":
                    if "смарт_часы" in self.inventory:
                        if "способ_убийства" in self.discovered_clues:
                            print("💻 Дамп смарт-часов Радова уже снят: разряд тока через ремешок в 22:01 зафиксирован в блокноте.")
                        else:
                            print("💻 Вы подключили часы Радова. Они зафиксировали остановку сердца в 22:01 после разряда тока через ремешок!")
                            self.discovered_clues.add("способ_убийства")
                            self.offer_liam_bribe(source="часы")
                    else:
                        print("У вас нет сопряженного устройства Радова.")
                elif choice == "2":
                    if self.camera_restored:
                        self.watch_camera_recording()
                        return
                    if self.camera_branch_active:
                        print("⚠ Протокол камер уже был запущен ранее. Повторная калибровка невозможна.")
                        return
                    print("🚨 ВНИМАНИЕ: Вы активировали ветку камер! Двери серверной временно запечатаны до завершения взлома!")
                    self.camera_branch_active = True
                    self.hack_cameras()
                elif choice == "3":
                    if "флешка_вайса" in self.inventory:
                        if "флешка_расшифрована" in self.discovered_clues:
                            print("💾 Сектора флешки Вайса уже восстановлены: вся база корпорации, чертежи проекта «Омега» и компромат на Эмили у вас в руках.")
                        else:
                            self.beep()
                            print("💾 Вы вставили флешку Вайса в порт терминала и запустили глубокое сканирование кластеров...")
                            print("🔓 ВОССТАНОВЛЕНО! За тёртым разделом скрывался личный архив директора Вайса:")
                            print("   • Полный закрытый архив корпорации и секретные чертежи проекта «Омега» — технологии на десятки миллионов долларов;")
                            print("   • Чёрную бухгалтерию Вайса и черновик приказа, по которому он собирался повесить пропажу данных на секретаря Эмили!")
                            self.discovered_clues.add("флешка_расшифрована")
                            self.achievements.add("💾 Взломщик архивов (Восстановить удалённые данные с флешки Вайса)")
                    else:
                        print("❌ У вас нет флешки Вайса для подключения к терминалу.")
            elif obj == "техник":
                if self.trust["техник"] <= 0:
                    print("Лиам демонстративно отвернулся и игнорирует вас.")
                else:
                    print("🧑 Системный техник Лиам сидит у стойки и методично проверяет кабели питания на серверах. На вид он спокоен, лишь изредка поглядывает на мигающие индикаторы терминала; рядом с креслом стоит его плотно застёгнутая сумка с оборудованием.")
            elif obj in ["сумка", "сумку", "сумки", "сумка_лиама"]:
                if "смарт_часы" in self.inventory:
                    print("💼 Вы уже осмотрели и обыскали сумку Лиама — внутри остались только мультиметр, обжимные клещи и мотки витой пары. Смарт-часы Радова уже у вас.")
                elif "визит_лиама" not in self.discovered_clues:
                    print("💼 Рядом с креслом Лиама стоит плотно застёгнутая чёрная сумка с техническим оборудованием. Лезть в личные вещи сотрудника без веских оснований (улик, связывающих его с местом преступления) вы не решаетесь.")
                else:
                    print("💼 Помня о записи в журнале посетителей о визите Лиама, вы выжидаете момент, когда техник отвлекается на стойку, и осторожно приоткрываете клапан его сумки. На самом дне под бухтой кабелей блестят знакомые смарт-часы доктора Радова! Теперь их можно забрать (команда: взять часы или обыскать сумку).")
            elif obj in ["журнал_доступа", "журнал"]:
                print("📋 Электронный лог серверной: Доступ к стойкам открывался картой техника Лиама в 21:55 и 22:03 — сразу после гибели Радова.")
                if "журнал_доступа" not in self.discovered_clues:
                    self.discovered_clues.add("журнал_доступа")
                    print("📝 [Улика добавлена в блокнот: журнал_доступа]")
            elif obj in ["запись_камер", "запись", "камеры", "видео", "видеозапись"]:
                self.watch_camera_recording()
            else:
                print("Объект не найден.")
        elif self.current_location == "приемная":
            if obj == "секретарь":
                if self.trust["секретарь"] <= 0:
                    self.death_scene("истерика_эмили")
                elif self.trust["секретарь"] == 1:
                    if "записка" not in self.inventory:
                        print("👩 Секретарь Эмили бледна как полотно, её трясёт от страха и напряжения — правая рука судорожно сжимает в кармане халата острый канцелярский нож для бумаг (ещё одно резкое слово — и она сорвётся!). На краю стойки всё так же белеет оброненная ею записка с цифрами.")
                    else:
                        print("👩 Секретарь Эмили бледна как полотно, её трясёт от страха и напряжения — правая рука судорожно сжимает в кармане халата острый канцелярский нож для бумаг (ещё одно резкое слово — и она сорвётся!).")
                elif getattr(self, "emily_calmed", False):
                    if "записка" not in self.inventory:
                        print("👩 Секретарь Эмили держится гораздо спокойнее и с благодарностью смотрит на вас. Дрожь в её руках утихла, она аккуратно поправляет корпоративный бейдж. На краю стойки всё так же белеет оброненная ею записка с цифрами.")
                    else:
                        print("👩 Секретарь Эмили держится спокойно и собранно. После вашей поддержки страх отступил — она открыто смотрит на вас, готовая помочь расследованию.")
                else:
                    if "записка" not in self.inventory:
                        print("👩 Секретарь Эмили испуганно смотрит на ваш жетон, нервно теребя корпоративный бейдж. Прямо у неё под носом на краю стойки белеет оброненная ею смятая записка с цифрами.")
                    else:
                        print("👩 Секретарь Эмили испуганно смотрит на ваш жетон, нервно теребя корпоративный бейдж. Девушка явно напугана произошедшим и старается лишний раз не поднимать глаз.")
            elif obj in ["журнал_посетителей", "журнал"]:
                print("📖 Журнал посетителей: В 21:30 заходил директор Вайс. В 21:50 заходил техник Лиам.")
                self.discovered_clues.add("визит_лиама")
            else:
                print("Объект не найден.")

    def press_object(self, obj):
        if isinstance(obj, list):
            obj = obj if obj else ""
        obj = str(obj).lower().strip()
        self.turns += 1
        if self.current_location == "офис_директора" and obj in ["тревожная_кнопка", "кнопка", "кнопку", "маячок", "красная_кнопка", "тревога"]:
            cnt = getattr(self, "button_presses", 0) + 1
            self.button_presses = cnt
            self.beep()
            if cnt == 1:
                print("🚨 ПИ-И-И-И-ИП! По всему кабинету вспыхивает малиновая сирена, а из потолка с шипением выезжает динамик охраны.")
                print("🚪 Дверь с грохотом распахивается — в кабинет врываются двое амбалов в чёрных костюмах и с электрошокерами наперевес. Они замирают, переводя взгляд с вас, застывшего с пальцем на красной кнопке, на директора Вайса у окна.")
                print("👨 Вайс медленно поворачивается, не снимая беспроводную гарнитуру, смотрит на охрану, потом на вас, и ледяным тоном говорит в микрофон: '...Секунду, коллеги, у нас тут экстренный аудит мелкой моторики'. Затем обращается к амбалам: 'Отбой, парни. Это детектив проверяет, не заедает ли пружина у кнопки вызова. Видите? Работает безупречно. Можете идти'.")
                print("👮 Старший охранник тяжело вздыхает, косится на вас как на ребёнка в музее и закрывает дверь.")
                self.achievements.add("🔴 Любопытная Варвара (Нажать красную тревожную кнопку прямо перед носом у директора Вайса)")
                return
            phrases = [
                "🚨 ПИП! Охрана снова распахивает дверь, видит вас у кнопки и молча, без единого слова, закрывает её обратно. Вайс в гарнитуру: '...Да, это снова он. Нет, пальцы пока на месте.'",
                "🚨 ПИП! В динамике на потолке раздаётся усталый голос начальника охраны: 'Детектив, это тревожная кнопка, а не спиннер. Пожалуйста, отойдите от стола.'",
                "🚨 ПИП! Вайс не оборачиваясь достаёт из кармана брелок, что-то нажимает, и красная кнопка отвечает вам вежливым механическим писком — судя по всему, он только что перевёл её в режим беззвучного детского симулятора.",
                "🚨 ПИП! Из-за двери доносится глухой стук — это старший охранник в коридоре приложился лбом о косяк, услышав знакомый сигнал.",
                "🚨 ПИП! Вайс на секунду прикрывает микрофон гарнитуры: 'Если вы набьёте на ней азбукой Морзе имя убийцы — я лично выпишу вам премию. А пока это просто бессмысленный спам!'",
                "🚨 ПИП! В кабинет заглядывает один из охранников с кружкой чая в руке: 'Вы там скоро? У нас пересменка через десять минут, мы уже ставки делаем, сколько раз вы ещё нажмёте.'",
                "🚨 ПИП! В кабинет врывается уже другой охранник — в бронежилете и каске — но старший тут же затаскивает его обратно в коридор за шиворот: 'Тихо, это наш детектив, у него просто нервный тик, не спугни!'",
                "🚨 ПИП! Дверь приоткрывается на пару сантиметров, в щель просовывается рука охраны с шоколадкой и кладёт её на край стола: 'Держите, детектив, пожуйте — может, руки займёте.'",
                "🚨 ПИП! Вайс на секунду замолкает, медленно выдыхает в окно и говорит в гарнитуру: '...Запишите в расходы компании: один новый палец для детектива, если он нажмёт десятый раз.'",
                "🚨 ПИП! Из-за двери доносится дружный храп — похоже, после девяти ложных тревог личная охрана Вайса окончательно забила на сигнал и уснула прямо на посту в коридоре."
            ]
            idx = (cnt - 1) % len(phrases)
            print(phrases[idx])
        else:
            print("❌ Здесь не на что нажимать.")

    def search_object(self, obj):
        if isinstance(obj, list):
            obj = obj[0] if obj else ""
        obj = str(obj).lower().strip()
        self.turns += 1
        if self.current_location == "место_преступления" and obj in ["труп", "тело", "радов", "радова", "покойник", "убитый", "жертва"]:
            if getattr(self, "corpse_searched", False):
                print("🧤 Вы уже тщательно обыскали карманы и одежду доктора Радова: кроме пропуска, чека, следа от сорванных часов и серого ворса на рукаве, ничего больше нет.")
                return
            self.corpse_searched = True
            self.discovered_clues.add("серый_ворс")
            print("🧤 Вы надеваете нитриловые перчатки и приступаете к тщательному обыску тела доктора Радова. В нагрудном кармане белого лабораторного халата вы находите пластиковый пропуск с магнитной полосой, две погнутые канцелярские скрепки и смятый чек из ночного вендингового автомата с кофе.")
            print("   Внутренний карман пиджака оказывается пуст, за исключением обрывка распечатки с формулами квантовой коррекции ошибок и крошечного обломка графитового стержня. Ни денег, ни личного смартфона при погибшем нет — похоже, убийца забирал не ценности, а что-то конкретное.")
            print("   Осматривая манжеты и запястья в ходе обыска, вы замечаете на левой руке характерный светлый след на коже от ремешка наручного гаджета — смарт-часов на месте нет, хотя застёжка явно была сорвана в спешке. На отвороте правого рукава также заметны микроскопические волокна серого ворса (улика добавлена в блокнот).")
            return
        if self.current_location == "серверная" and obj in ["техник", "лиам", "сумка", "сумку", "вещи", "смарт_часы", "часы"]:
            self.take_item("смарт_часы")
            return
        if obj:
            self.examine_object(obj)
        else:
            print("❌ Что или кого именно вы хотите обыскать?")

    def take_item(self, item):
        if isinstance(item, list):
            item = "_".join(item)
        item = item.lower().strip()
        self.turns += 1
        note_aliases = set(entity_dict.get("записка", [])) | {
            "записка", "записку", "бумажка", "бумажку", "код",
            "листок", "листочек", "клочок", "стикер", "записочка", "записочку",
            "бумаженция", "бумаженцию"
        }
        note_stems = ("записк", "бумаж", "лист", "клоч", "стикер", "шифр", "парол", "кодик", "пин")
        if self.current_location == "приемная" and (item == "документы" or item in note_aliases or any(item.startswith(st) for st in note_stems)):
            if "записка" in self.inventory:
                print("Вы уже взяли её.")
            else:
                self.emily_note_discussed = True
                self.inventory.add("код_от_сейфа")
                self.inventory.add("записка")
                print("💼 Вы подбираете со стойки прямо перед носом у Эмили бумажку с кодом: 'Код от сейфа в кабинете Р.: 884129'.")
        elif self.current_location == "серверная" and (item == "часы" or item == "смарт_часы"):
            if "визит_лиама" in self.discovered_clues and "смарт_часы" not in self.inventory:
                self.inventory.add("смарт_часы")
                print("💼 Вы обыскали сумку техника Лиама и нашли смарт-часы Радова!")
            elif "визит_лиама" not in self.discovered_clues:
                print("С чего бы вам обыскивать личные вещи техника без оснований? Проверьте сначала журнал посетителей.")
            else:
                print("Вы уже забрали часы.")
        elif self.current_location == "место_преступления" and item in ["документы", "документы_радова", "чертежи_омега", "отчет", "бумаги"]:
            if "документы_радова" in self.discovered_clues and "чертежи_омега" not in self.inventory:
                self.inventory.add("чертежи_омега")
                print("📂 Вы аккуратно собираете со стола отчёт доктора Радова и рабочие чертежи проекта «Омега», приобщая их к материалам расследования.")
                print("   Эти бумаги ясно показывают: секретарь Эмили не имела никакого отношения к секретным разработкам и мотива убийства у неё не было.")
            elif "документы_радова" not in self.discovered_clues:
                print("Сначала внимательно осмотрите документы на столе, чтобы понять, относятся ли они к делу.")
            else:
                print("Отчёт и чертежи проекта «Омега» уже приобщены к вашим материалам дела.")
        elif self.current_location == "офис_директора" and item in ["письмо", "любовное_письмо", "письмецо", "послание", "любовное_послание"]:
            if "любовное_письмо" in self.inventory:
                print("Вы уже забрали любовное письмо Эмили со стола директора.")
            elif "любовное_письмо" not in self.discovered_clues:
                print("Вы пока не видите на столе никакого письма — сначала осмотрите стол в кабинете Вайса.")
            else:
                self.inventory.add("любовное_письмо")
                print("💌 Вы аккуратно забираете со стола любовное письмо секретаря Эмили к директору Вайсу и приобщаете его к делу.")
        elif self.current_location == "офис_директора" and item in ["ампула", "ампулу", "противоядие", "ампула_противоядия"]:
            if "ампула_противоядия" in self.inventory or getattr(self, "antidote_used", False):
                print("Вы уже забрали ампулу противоядия из стола Вайса.")
            elif "любовное_письмо" not in self.discovered_clues:
                print("Вы пока не видите здесь никакой ампулы — сначала осмотрите стол в кабинете Вайса.")
            else:
                self.inventory.add("ампула_противоядия")
                print("🧪 Вы аккуратно забираете ампулу с противоядием из стола Вайса.")
        elif self.current_location == "место_преступления" and item in ["чашка", "чашку", "кружка", "кружку", "чашка_чая", "чай", "чая"]:
            if "чашка_чая" in self.inventory:
                print("Вы уже упаковали опрокинутую чашку с остатками чая в пакет для улик.")
            else:
                self.inventory.add("чашка_чая")
                self.discovered_clues.add("цианид")
                print("🧤 Вы аккуратно поднимаете опрокинутую чашку с пола и помещаете её в герметичный пакет для улик. Следы цианида на дне зафиксированы!")
        elif self.current_location == "место_преступления" and item in ["ворс", "серый_ворс", "серого_ворса", "ворсинка", "ворсинку"]:
            if "серый_ворс" in self.inventory:
                print("Вы уже собрали серый технический ворс в пакет для улик.")
            elif "серый_ворс" in self.discovered_clues:
                self.inventory.add("серый_ворс")
                print("🧵 Вы аккуратно собираете мелкий серый технический ворс с подоконника в криминалистический пакетик и убираете в инвентарь.")
            elif self.turns > 4:
                print("На подоконнике уже пусто — мелкий серый ворс бесследно сдуло сквозняком во двор.")
            else:
                print("Сначала внимательно осмотрите подоконник у окна ('осмотреть окно'), чтобы заметить мелкие следы.")
        elif self.current_location == "место_преступления" and item in ["флешка", "флешку", "флешка_вайса"]:
            if "флешка_вайса" in self.inventory or "флешка_расшифрована" in self.discovered_clues:
                print("Вы уже забрали флешку Вайса из сейфа.")
            elif not getattr(self, "safe_opened", False):
                print("Сейф в кабинете Радова ещё заперт! Сначала откройте его ('осмотреть сейф').")
            else:
                self.inventory.add("флешка_вайса")
                print("💾 Вы забираете из открытого сейфа флешку Вайса.")
        else:
            print("Этот предмет нельзя взять или его здесь нет.")

    def interrogate(self, person, topic):
        if isinstance(person, list):
            if len(person) >= 2:
                topic = person[ 1 ]
                person = person[ 0 ]
            elif len(person) == 1:
                person = person[ 0 ]
                topic = "неизвестно"

        person = person.lower().strip()
        topic = topic.lower().strip().replace("ё", "е")
        topic_aliases = {
            "часов": "часы", "часам": "часы", "часами": "часы", "часах": "часы",
            "смарт_часов": "смарт_часы", "смарт_часами": "смарт_часы",
            "флешки": "флешка", "флешку": "флешка", "флешкой": "флешка", "флешке": "флешка",
            "ампулы": "ампула", "ампулу": "ампула", "ампулой": "ампула", "ампуле": "ампула",
            "письма": "письмо", "письму": "письмо", "письмом": "письмо", "письме": "письмо",
            "любовного_письма": "любовное_письмо", "любовном_письме": "любовное_письмо",
            "парика": "парик", "парику": "парик", "париком": "парик", "парике": "парик",
            "цианида": "цианид", "цианидом": "цианид", "цианиде": "цианид",
            "ворса": "серый_ворс", "серого_ворса": "серый_ворс",
            "записи": "запись_камер", "камер": "запись_камер", "камеры": "запись_камер",
            "чертежей": "чертежи_омега", "чертежи": "чертежи_омега",
            "чашка": "чашка_чая", "чашку": "чашка_чая", "чашке": "чашка_чая",
            "чашки": "чашка_чая", "чашкой": "чашка_чая", "кружка": "чашка_чая",
            "кружку": "чашка_чая", "кружке": "чашка_чая", "кружки": "чашка_чая",
            "омега": "чертежи_омега", "омегу": "чертежи_омега", "омеги": "чертежи_омега",
            "омеге": "чертежи_омега", "омегой": "чертежи_омега", "проект": "чертежи_омега",
            "проекта": "чертежи_омега", "проекту": "чертежи_омега", "проекте": "чертежи_омега",
            "проектом": "чертежи_омега", "проект_омега": "чертежи_омега",
            "проекта_омега": "чертежи_омега", "проекту_омега": "чертежи_омега",
            "проекте_омега": "чертежи_омега", "проектом_омега": "чертежи_омега",
            "документов": "документы_радова", "документы": "документы_радова",
        }
        if topic in topic_aliases:
            topic = topic_aliases[topic]
        else:
            def _stem_topic(w):
                if len(w) <= 3:
                    return w
                for suf in ("иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими",
                            "ую", "юю", "ая", "яя", "ое", "ее", "ой", "ей", "ом", "ем",
                            "ым", "им", "ия", "ья", "ие", "ье", "ов", "ев", "ам", "ям",
                            "ах", "ях", "у", "ю", "а", "я", "о", "е", "ы", "и", "ь"):
                    if w.endswith(suf) and len(w) - len(suf) >= 3:
                        return w[:-len(suf)]
                return w
            stemmed_topic = "_".join(_stem_topic(p) for p in topic.split("_"))
            stem_map = {
                "час": "часы", "смарт_час": "смарт_часы", "флешк": "флешка",
                "ампул": "ампула", "письм": "письмо", "любовн_письм": "любовное_письмо",
                "парик": "парик", "цианид": "цианид", "сер_ворс": "серый_ворс",
                "визит_лиам": "визит_лиама", "способ_убийств": "способ_убийства",
                "запис_камер": "запись_камер", "чертеж_омег": "чертежи_омега",
                "проект_омег": "чертежи_омега", "омег": "чертежи_омега", "проект": "чертежи_омега",
                "документ_радов": "документы_радова",
            }
            if stemmed_topic in stem_map:
                topic = stem_map[stemmed_topic]
        self.turns += 1

        if person == "труп":
            print("🕵 Вы строго смотрите на покойника и задаете ему вопрос... Но труп Радова безответно молчит.")
            self.achievements.add("🎭 Некромант (Попытаться провести допрос мертвеца)")
            return

        if person not in self.trust:
            print("Этого персонажа нет.")
            return

        if topic == "успокоить":
            if person == "секретарь":
                if self.trust["секретарь"] <= 0:
                    self.death_scene("истерика_эмили")
                    return
                if not getattr(self, "emily_calmed", False):
                    self.emily_calmed = True
                    self.trust["секретарь"] = min(3, self.trust["секретарь"] + 1)
                    self.locations["приемная"]["desc"] = "Светлый холл перед кабинетами. За стойкой сидит секретарь Эмили — после разговора с вами она успокоилась и держится гораздо увереннее."
                    if hasattr(self, "_orig_descs"):
                        self._orig_descs["приемная"] = self.locations["приемная"]["desc"]
                    print("🤝 Вы мягко опускаете блокнот и спокойным, ровным голосом говорите: 'Эмили, выдохните. Я здесь не для того, чтобы обвинять невиновных — я разберусь, кто подставил вас и убил Радова. Вам ничего не угрожает.'")
                    print("👩 Эмили судорожно вздыхает, медленно разжимает пальцы в кармане халата и вытирает выступившую слезу: 'Спасибо, детектив... Простите за эту слабость. Впервые кто-то заговорил со мной по-человечески. Я больше не буду паниковать и помогу всем, чем смогу.'")
                    print(f"💖 Эмили успокоилась! Её доверие повысилось ({self.trust['секретарь']}/3).")
                else:
                    print("👩 Эмили тепло и спокойно улыбается вам: 'Спасибо за поддержку, детектив. Я уже взяла себя в руки и держусь уверенно. Если вам нужны сведения — спрашивайте.'")
            elif person == "директор":
                print("👨 Вайс холодно приподнимает бровь: 'Я абсолютно спокоен, детектив. Сберегите утешения для тех, у кого сдают нервы, и займитесь делом.'")
            elif person == "техник":
                print("🧑 Лиам нервно усмехается, потирая шею: 'Да я в порядке, шеф, просто ночная смена и весь этот бардак выматывают...'")
            return

        if topic in ["стаж_работы", "стаж", "работа"]:
            work_answers = {
                "секретарь": "👩 Эмили поправляет бейдж и тихо говорит: 'Я устроилась сюда всего четыре месяца назад, сразу после колледжа. Поначалу всё казалось работой мечты, пока доктор Радов не начал срываться на всех подряд...'",
                "директор": "👨 Вайс усмехается, поправляя запонки: 'Я основал этот научно-производственный центр двенадцать лет назад. Каждый камень и каждый контракт здесь — моих рук дело.'",
                "техник": "🧑 Лиам почёсывает затылок, глядя на мигающие стойки: 'Я в серверной уже третий год пашу. Пришёл ещё до запуска проекта «Омега» — всю здешнюю сеть с нуля поднимал.'",
            }
            print(work_answers[person])
            return

        RADOV_TOPICS = {"труп", "радов", "радова", "убитый", "покойник", "доктор", "жертва", "тело"}
        if topic in RADOV_TOPICS:
            print(random.choice(RADOV_RESPONSES[person]))
            if random.random() < 0.3:
                self.discovered_clues.add(f"мнение_{person}_о_радове")
                print(f"📓 Вы записали в блокнот: мнение ({person}) о Радове.")
            return

        if topic in CHARACTER_OPINIONS.get(person, {}):
            print(random.choice(CHARACTER_OPINIONS[person][topic]))
            if topic != person:
                clue_key = f"мнение_{person}_о_{topic}"
                if clue_key not in self.discovered_clues:
                    self.discovered_clues.add(clue_key)
                    names_ru = {"секретарь": "Эмили", "директор": "Вайса", "техник": "Лиама"}
                    who_ru = {"секретарь": "Эмили", "директор": "Вайс", "техник": "Лиам"}
                    print(f"📓 Вы записали в блокнот: мнение ({who_ru.get(person, person)}) про {names_ru.get(topic, topic)}.")
            return

        if self.trust[person] <= 0:
            self.beep()
            print(f"👤 {person.capitalize()} в ярости или напуган до смерти. Он(а) отказывается говорить с вами!")
            if person == "директор":
                self.death_scene("охрана_вайса")
            if person == "секретарь":
                self.death_scene("истерика_эмили")
            return

        # Защита от метагейминга: нельзя допрашивать о ещё не найденных уликах и предметах
        known_evidence = set(self.discovered_clues) | set(self.inventory)
        topic_requirements = {
            "цианид": {"цианид"},
            "серый_ворс": {"серый_ворс"},
            "любовное_письмо": {"любовное_письмо"},
            "письмо": {"любовное_письмо"},
            "способ_убийства": {"способ_убийства"},
            "запись_камер": {"запись_камер"},
            "визит_лиама": {"визит_лиама"},
            "смарт_часы": {"смарт_часы", "способ_убийства"},
            "часы": {"смарт_часы", "способ_убийства"},
            "флешка_вайса": {"флешка_вайса", "флешка_расшифрована"},
            "флешка": {"флешка_вайса", "флешка_расшифрована"},
            "флешка_расшифрована": {"флешка_расшифрована"},
            "ампула_противоядия": {"ампула_противоядия"},
            "ампула": {"ампула_противоядия"},
            "чертежи_омега": {"чертежи_омега", "документы_радова"},
            "чашка_чая": {"чашка_чая", "цианид"},
            "документы_радова": {"чертежи_омега", "документы_радова"},
        }
        if topic in topic_requirements and not (known_evidence & topic_requirements[topic]):
            no_clue_phrases = [
                "🕵 Вы чуть было не задали этот вопрос, но вовремя прикусили язык: в вашем блокноте и карманах пока пусто насчёт этого. Предъявлять нечего — сначала нужно найти реальную зацепку!",
                "🕵 Вы открываете рот, чтобы прижать собеседника, но вовремя осекаетесь: у вас на руках пока нет ни единой зацепки об этом. Голословные догадки только спугнут подозреваемого — сначала найдите улику!",
            ]
            print(random.choice(no_clue_phrases))
            return

        if person == "секретарь":
            if topic in ["любовное_письмо", "письмо"]:
                print("👩 Эмили заливается слезами: 'Да, я люблю Вайса! И я просила его защитить меня от придирок Радова! Но мы никого не убивали!'")
                self.trust["секретарь"] -= 1
            elif topic in ["код", "сейф", "сейф_радова", "сейф_вайса", "записка", "код_от_сейфа"]:
                self.emily_note_discussed = True
                if "записка" in self.inventory:
                    print("👩 Эмили всплёскивает руками и смущённо краснеет: 'Ой, боже... Она всё это время лежала прямо передо мной на стойке?! Я с самого вечера так трясусь после случившегося, что в упор ничего перед носом не замечаю! Да, это код от сейфа в кабинете доктора Радова — я записала его по просьбе мистера Вайса ещё вчера и в спешке выронила...'")
                else:
                    print("👩 Эмили нервно оглядывает стол, в упор не замечая клочок бумаги у себя под носом: 'Ой, не напоминайте... Я вчера записывала код от сейфа в кабинете доктора Радова по просьбе мистера Вайса и куда-то его обронила! У меня всё из рук валится от страха, сама не понимаю, куда он подевался...'")
            elif topic in ["флешка", "флешка_вайса", "флешка_расшифрована"]:
                if "флешка_расшифрована" in self.discovered_clues:
                    print("👩 Эмили бледнеет, глядя на распечатку с флешки: 'Он... он собирался свалить утечку на меня?! А я ему верила... Детектив, я расскажу всё, что знаю!'")
                    self.trust["секретарь"] = 3
                    print("💖 Доверие Эмили полностью восстановлено (3/3)!")
                else:
                    print("👩 Эмили: 'Мистер Вайс часто носил с собой эту флешку, но на ней всегда стояло корпоративное шифрование. Я не знаю, что внутри.'")
            elif topic in ["ампула", "ампула_противоядия"]:
                print("👩 Эмили удивлённо моргает: 'Ампула в столе Вайса? Не знаю... У директора хроническая паранойя после угроз конкурентов, он вечно таскает какие-то препараты.'")
            elif topic in ["часы", "смарт_часы"]:
                print("👩 Эмили: 'Это же смарт-часы доктора Радова! Он никогда их не снимал — они следили за его пульсом и открывали доступ в лабораторию.'")
            elif topic in ["чашка", "чашка_чая", "кружка"]:
                print("👩 Эмили тихо вздыхает: 'Это любимая керамическая кружка доктора Радова — он всегда заваривал себе крепкий зелёный чай перед ночной сменой и никому не разрешал к ней прикасаться...'")
            elif topic in ["документы", "чертежи_омега", "документы_радова"]:
                print("👩 Эмили: 'Я только печатала общие отчёты. К закрытым формулам проекта «Омега» у меня даже допуска не было — это уровень Радова и Вайса.'")
            elif topic in ["журнал_посетителей", "визит_лиама"]:
                print("👩 Эмили кивает: 'Да, я всё записала в книгу. Мистер Вайс заходил около половины десятого, а Лиам прошёл в лабораторию ближе к десяти вечера — сказал, что нужно проверить сетевой кабель.'")
            elif topic in ["журнал_доступа", "терминал"]:
                print("👩 Эмили: 'В серверную после восьми вечера пускает только электронный ключ техника. У меня туда доступа нет.'")
            elif topic in ["серый_ворс", "окно"]:
                print("👩 Эмили осматривает свой белый халат: 'Серый технический ворс? Нет, у нас такие комбинезоны носят только инженеры и сисадмины в серверной.'")
            elif topic in ["запись_камер"]:
                print("👩 Эмили вскрикивает, прикрыв рот рукой: 'На записи Лиам?! Значит, это он подменил что-то у двери доктора!'")
            elif topic in ["цианид"]:
                print("👩 Эмили в ужасе отшатывается: 'Цианид?! Боже... В нашей лаборатории даже реактивов таких нет! Кто мог принести яд в здание?'")
            elif topic in ["способ_убийства"]:
                print("👩 Эмили бледнеет: 'Удар током через ремешок часов?! Господи, в электронике у нас разбирается только сам Радов и техник Лиам...'")
            elif topic in ["страх", "испуг", "паника"]:
                print("👩 Эмили судорожно вздыхает и обхватывает себя руками: 'А как мне не бояться, детектив?! Прямо за стеной убили человека, пока я сидела здесь за стойкой и ничего не слышала! К тому же вчера доктор Радов при всех кричал, что уволит меня и устроит проверку... Я в ужасе, что теперь все решат, будто это я!'")
            else:
                print("👩 Эмили: 'Простите, детектив, я правда ничего не знаю об этом...'")
                self.trust["секретарь"] -= 1
                self.asked_bad_questions += 1
        elif person == "директор":
            if topic in ["любовное_письмо", "письмо"]:
                print("👨 Вайс кричит: 'Тише! Это личные дела компании! Вы не имеете права лезть в мою личную жизнь!'")
                self.trust["директор"] -= 2
            elif topic in ["флешка", "флешка_вайса", "флешка_расшифрована"]:
                if "флешка_расшифрована" in self.discovered_clues:
                    print("👨 Вайс багровеет и резко понижает голос: 'Откуда вы... Это черновики реструктуризации! Офшоры — для защиты активов! Не смейте размахивать этим, иначе мои юристы сотрут вас в порошок!'")
                    self.trust["директор"] -= 2
                else:
                    print("👨 Вайс: 'Да, моя флешка. Я давал её Радову для работы. Если она пустая — значит, он сам всё стёр.'")
            elif topic in ["ампула", "ампула_противоядия"]:
                print("👨 Вайс нервно поправляет галстук: 'Это личная аптечка. В наше время топ-менеджер обязан иметь антидот на случай промышленного диверсанта.'")
            elif topic in ["парик_вайса", "парик"]:
                print("👨 Вайс заливается пунцовой краской, машинально хватается за макушку и шипит сквозь зубы: 'Уберите это немедленно, детектив! Ни слова прессе — это итальянский ручной работы шевелюрный протез для деловых переговоров!'")
                self.trust["директор"] = max(0, self.trust["директор"] - 1)
            elif topic in ["код", "записка", "код_от_сейфа", "сейф_радова"]:
                print("👨 Вайс хмыкает: 'Код от старого сейфа Радова? Да, я просил Эмили записать его на случай аудита, но в его железный ящик мне лезть незачем.'")
            elif topic in ["сейф", "сейф_вайса"]:
                if "парик_вайса" in self.inventory:
                    print("👨 Вайс багровеет и сжимает кулаки: 'Я не намерен обсуждать содержимое моего личного сейфа! Если хоть слово просочится за пределы кабинета — мои адвокаты вас уничтожат!'")
                    self.trust["директор"] = max(0, self.trust["директор"] - 1)
                else:
                    print("👨 Вайс бросает самодовольный взгляд в угол кабинета: 'Мой личный сейф оснащён военным биометрическим сканером сетчатки. Даже если вы приведёте сюда взвод медвежатников, без моего собственного глаза эта титановая дверь не откроется!'")
            elif topic in ["часы", "смарт_часы"]:
                print("👨 Вайс: 'Корпоративный гаджет. Я лично закупал такие для ведущих инженеров, чтобы отслеживать их состояние при переработках.'")
            elif topic in ["документы", "чертежи_омега", "документы_радова"]:
                print("👨 Вайс холодно чеканит: 'Проект «Омега» — интеллектуальная собственность корпорации. Утечка этих чертежей обойдётся нам в миллиард.'")
            elif topic in ["журнал_посетителей", "визит_лиама"]:
                print("👨 Вайс: 'Да, я заходил к Радову в 21:30 обсудить сроки сдачи. Он был жив и здоров. А вот что там делал техник в 21:50 — спросите у него!'")
            elif topic in ["журнал_доступа", "терминал"]:
                print("👨 Вайс: 'За серверную и логи отвечает Лиам. Если в системе бардак — я уволю его сегодня же.'")
            elif topic in ["серый_ворс", "окно"]:
                print("👨 Вайс брезгливо смотрит на пиджак: 'Мой костюм сшит из итальянского кашемира, детектив. Дешёвую синтетику ищите на техперсонале.'")
            elif topic in ["запись_камер"]:
                print("👨 Вайс стучит кулаком по столу: 'Я так и знал! Эта крыса Лиам всё-таки работал на конкурентов!'")
            elif topic in ["цианид"]:
                print("👨 Вайс напрягается: 'Яд? В моей лаборатории? Найдите того, кто пронёс эту дрянь мимо охраны!'")
            elif topic in ["чашка", "чашка_чая", "кружка"]:
                print("👨 Вайс вспоминает: 'Когда я заходил к Радову в 21:30, эта чашка стояла у него на столе ещё целой и полной — он как раз собирался сделать глоток, когда я выходил из кабинета.'")
            elif topic in ["способ_убийства"]:
                print("👨 Вайс мрачнеет: 'Перепрошить контроллер питания в часах... Это ювелирная хакерская работа. Я в коде не смыслю, в отличие от нашего айтишника.'")
            else:
                print("👨 Вайс: 'Глупый вопрос. У вас нет улик.'")
                self.trust["директор"] -= 1
                self.asked_bad_questions += 1

        elif person == "техник":
            if topic in ["часы", "смарт_часы"]:
                print("🧑 Лиам начинает сильно нервничать, пот катится с его лба: 'Какие часы?! Я ничего не брал! Мало ли у кого такие же!'")
            elif topic in ["флешка", "флешка_вайса", "флешка_расшифрована"]:
                if "флешка_расшифрована" in self.discovered_clues:
                    print("🧑 Лиам присвистывает: 'Ого, ты смог вскрыть скрытый раздел Вайса? Старик реально хотел повесить утечку на бедную Эмили... Вот же акула!'")
                else:
                    print("🧑 Лиам пожимает плечами: 'Флешка шефа? На ней аппаратное шифрование, но через мой терминал в серверной можно попробовать вытащить битые сектора.'")
            elif topic in ["ампула", "ампула_противоядия"]:
                print("🧑 Лиам ухмыляется: 'Антидот у Вайса? Походу, директор сам кого-то травить боялся. К моим серверам химия отношения не имеет.'")
            elif topic in ["любовное_письмо", "письмо"]:
                print("🧑 Лиам фыркает: 'Да весь офис знал, что Эмили сохнет по шефу. Только Вайсу наплевать на всех, кроме своих акций.'")
            elif topic in ["код", "сейф", "сейф_радова", "сейф_вайса", "записка", "код_от_сейфа"]:
                print("🧑 Лиам: 'Физические замки — не мой профиль. Я по цифре, а не по железным ящикам.'")
            elif topic in ["документы", "чертежи_омега", "документы_радова"]:
                print("🧑 Лиам пожимает плечами: 'Проект «Омега»... Слышал, что там какая-то дорогая разработка, но у меня даже допуска к закрытым папкам Радова нет — я только за железо и сеть отвечаю.'")
            elif topic in ["журнал_посетителей", "визит_лиама"]:
                print("🧑 Лиам дёргается: 'Ну заходил я в 21:50! Роутер у него в кабинете барахлил, я перезагрузил и сразу ушёл! Он живой был!'")
            elif topic in ["журнал_доступа", "терминал"]:
                print("🧑 Лиам: 'Я сисадмин, я по сто раз за вечер в серверную хожу. Что криминального в моих логах?'")
            elif topic in ["серый_ворс", "окно"]:
                print("🧑 Лиам машинально одёргивает рукав серой толстовки: 'Мало ли откуда ворс надуло! Окно же открыто было!'")
            elif topic in ["запись_камер"]:
                print("🧑 Лиам бледнеет как мел: 'Ты... ты восстановил видеопоток?! Это монтаж! Камеры глючили!'")
                self.trust["техник"] -= 1
            elif topic in ["цианид"]:
                print("🧑 Лиам сглатывает: 'Какой ещё цианид?! Я вообще в химикатах не шарю, я с паяльником и кодом работаю!'")
            elif topic in ["чашка", "чашка_чая", "кружка"]:
                print("🧑 Лиам пожимает плечами: 'Обычная офисная кружка с его рабочего стола, он с ней вечерами из лаборатории не вылезал. Я в его дела и напитки не лезу — моё дело за серверами следить.'")
            elif topic in ["способ_убийства"]:
                print("🧑 Лиам резко бледнеет и начинает заикаться: 'Разряд... через ремешок?! Да там защита от перегрузки стоит, её только... только с рут-доступом обойти можно!'")
                self.trust["техник"] -= 1
            else:
                print("🧑 Лиам: 'Чувак, я просто настраиваю сеть.'")
                self.trust["техник"] -= 1
                self.asked_bad_questions += 1

    def sunset_with_emily(self):
        self.turns += 1
        if self.current_location != "приемная":
            print("🚶 Эмили сейчас за стойкой регистрации в приёмной. Сначала вернитесь в холл.")
            return
        if self.trust["секретарь"] < 3:
            print("😨 Эмили вжимается в кресло и испуганно сжимает руку в кармане халата:")
            print("   'Не подходите ко мне, детектив! Вы давили на меня на допросах, как палач, а теперь зовёте куда-то уйти?! Отойдите от стойки!'")
            return

        killer_clues = {"журнал_доступа", "цианид", "серый_ворс", "визит_лиама", "способ_убийства", "запись_камер"}
        found_killer_clues = len(self.discovered_clues.intersection(killer_clues))

        if len(self.discovered_clues) < 5 or found_killer_clues < 3:
            print("👩 Эмили нервно теребит край бейджа и с тревогой смотрит на стеклянные двери холла:")
            print("   'Уйти? Прямо сейчас?! Детектив, убийца доктора Радова всё ещё в здании, служба безопасности заблокировала периметр,")
            print("    а под подозрением остаёмся я и мистер Вайс! Я не сделаю ни шагу из этого здания, пока вы не соберёте все улики и не докажете мою невиновность!'")
            return

        if "флешка_расшифрована" not in self.discovered_clues:
            print("👩 Эмили опускает глаза и тихо качает головой, бросая испуганный взгляд в сторону кабинета директора:")
            print("   'Я хочу уйти, детектив... правда хочу. Но мистер Вайс держит меня на крючке — он угрожал повесить на меня утечку данных и доступ к кодам.")
            print("    Если у вас нет компромата с его флешки, его юристы уничтожат меня, едва я выйду за порог!'")
            return

        if getattr(self, "bribed_by_liam", False):
            print("\n" + "=" * 55)
            self.print_slow("🕵 Вы подходите к стойке регистрации с тяжёлой сумкой наличных Лиама в одной руке и зашифрованным кейсом с уликами в другой. В открытый суд вам нельзя — Лиам тут же сдаст вас за взятку.")
            self.print_slow("📱 Вместо этого вы запускаете с терминала приёмной анонимный протокол сброса данных: полный пакет улик против техника Лиама уходит напрямую в отдел по расследованию убийств без единого упоминания вашего имени.")
            if "чертежи_омега" in self.inventory or "документы_радова" in self.discovered_clues:
                self.print_slow("📂 Вы прикрепляете к анонимному пакету отчёт и чертежи проекта «Омега», окончательно доказывая мотив шпионажа Лиама и снимая любые подозрения с Эмили.")
            self.print_slow("💾 Затем вы кладёте перед Эмили восстановленную флешку Вайса с черновиком её подставы: 'Больше Вайс тебя не тронет, Эмили. Собирайся — через пять минут здесь будет спецназ, а нам пора исчезнуть.'")
            self.print_slow("👩 Эмили потрясённо смотрит на файлы, затем на вас — и с облегчённой улыбкой снимает бейдж, беря вас под руку.")
            if "чертежи_омега" in self.inventory:
                self.print_slow("📐 В придачу к цифровой копии на флешке у вас в плаще лежат и подлинные рабочие чертежи проекта «Омега» со стола Радова — теперь у корпорации не осталось даже резервного экземпляра.")
            self.print_slow("🚨 Едва за вашими спинами захлопываются стеклянные двери корпорации, к чёрному ходу с сиренами подлетают патрульные машины, вяжущие ошарашенного Лиама. А вы с Эмили садитесь в машину и уезжаете в багровый закат — с девушкой, полмиллионом кровавого кэша Лиама и флешкой «Омега» на десятки миллионов долларов!")
            self.print_slow("✨ Годами ваша личная жизнь напоминала затянувшийся осенний дождь: пустая квартира, остывший кофе на столе, бесконечные чужие тайны и никого, кто ждал бы дома. Но сейчас, глядя на спокойную улыбку Эмили на соседнем сиденье, вы впервые за много лет понимаете: серые будни остались позади, и теперь у вас по-настоящему всё хорошо.")
            print("\n⚡ КОНЦОВКА 13: ГРОССМЕЙСТЕР ТЕНЕЙ (ТРОЙНОЙ КУШ В ЗАКАТЕ)")
            self.achievements.add("👑 Гроссмейстер теней (Кинуть Лиама на взятку, анонимно сдать его копам и уехать в закат с Эмили и флешкой «Омега»)")
            self.show_end_screen()
            return

        print("\n" + "=" * 55)
        self.print_slow("🌅 Вы молча подходите к стойке регистрации, кладёте на полированную поверхность папку с неопровержимыми уликами против техника Лиама и набираете номер дежурной части.")
        self.print_slow("🕵 'Говорит детектив. Высылайте опергруппу в квантовую лабораторию — убийца системный техник Лиам. Секретарь Эмили полностью непричастна, все доказательства на ресепшене.'")
        if "чертежи_омега" in self.inventory or "документы_радова" in self.discovered_clues:
            self.print_slow("📂 Вы также прикладываете к досье найденный отчёт и чертежи проекта «Омега» — они окончательно подтверждают мотив промышленного шпионажа со стороны Лиама и полностью снимают тень с Эмили.")
        self.print_slow("🕵 'И передайте шефу... моё расследование окончено. Я подаю в отставку.'")
        self.print_slow("👩 Эмили потрясённо выдыхает: напряжение последних часов наконец отпускает её. Она снимает корпоративный бейдж, выходит из-за стойки и с тёплой улыбкой берёт вас под руку.")
        self.print_slow("💾 Вы незаметно сжимаете в кармане плаща восстановленную флешку Вайса с полным архивом корпорации и чертежами проекта «Омега» — и показываете Эмили файлы о её подставе.")
        if "любовное_письмо" in self.discovered_clues:
            self.print_slow("👩 Эмили горько усмехается, глядя на файлы: 'А я ведь писала ему то глупое письмо... Спасибо, что открыли мне глаза, детектив. Единственный, кто по-настоящему защитил меня — это вы.'")
        else:
            self.print_slow("👩 Увидев черновик приказа о собственной подставе, Эмили выдыхает с облегчением: 'Вы не просто нашли убийцу — вы спасли мою жизнь, детектив.'")
        self.print_slow("👩 'Вы правда всё это бросаете ради меня, детектив? Куда мы теперь поедем?'")
        self.print_slow("🌇 Вы оставляете блестящий жетон на стойке, толкаете тяжёлые стеклянные двери корпорации и садитесь с Эмили в машину. Вдвоём — с девушкой и данными на миллионы долларов — вы уезжаете навстречу густому багровому закату!")
        self.print_slow("✨ Вся ваша прежняя жизнь за пределами работы была серой и пустой: холодные вечера в одинокой квартире, сигаретный дым и привычка никого не подпускать близко. Но когда Эмили тихо кладёт ладонь на вашу руку и с нежностью смотрит на вас, вы ясно чувствуете — эта одинокая полоса наконец закончилась, и впереди начинается настоящая, светлая жизнь вдвоём.")
        print("\n⚡ КОНЦОВКА 3: РОМАНТИЧЕСКИЙ ФИНАЛ (УЕХАТЬ В ЗАКАТ)")
        self.achievements.add("🌅 Сердцеед в плаще (Доказать невиновность Эмили, раскрыть дело и уехать с ней в закат)")
        self.show_end_screen()

    def offer_liam_bribe(self, source="камеры"):
        offered_sources = getattr(self, "liam_bribe_sources", set())
        if getattr(self, "bribed_by_liam", False) or source in offered_sources:
            return
        offered_sources.add(source)
        self.liam_bribe_sources = offered_sources
        self.liam_bribe_offered = True
        self.bribed_by_liam = False

        print("\n" + "-" * 55)
        if source == "часы":
            self.print_slow("🧑 Системный техник Лиам бледнеет, глядя на графики импульса со смарт-часов на экране терминала. Он медленно застёгивает спортивную сумку и тихо, с хрипотцой говорит:")
            self.print_slow("🧑 'Постой, детектив... Не спеши передавать эти логи в протокол. В этой сумке — полмиллиона долларов наличными и доступ к закрытому оффшору за чертежи «Омега». Сотри этот дамп и повесь дело на секретаршу Эмили — она девчонка без связей, ничего не докажет. Вайса не трогай: он слишком влиятельный, с его юристами проблем не оберёшься. Половина суммы твоя. Согласен на сделку?'")
        else:
            self.print_slow("🧑 Системный техник Лиам бледнеет, глядя на мерцающий экран вашего КПК. Он медленно застёгивает спортивную сумку и тихо, с хрипотцой говорит:")
            self.print_slow("🧑 'Постой, детектив... Не спеши нажимать кнопку вызова. В этой сумке — полмиллиона долларов наличными и доступ к закрытому оффшору за чертежи «Омега». Удали эту запись и свали всё на секретаршу Эмили — она пустое место, её никто не прикроет. А против Вайса лезть себе дороже, он акула со связями. Половина куша твоя. Согласен на сделку?'")

        bribe_choice = input("\nПринять подкуп Лиама? (да / нет): ").strip().lower()

        if bribe_choice in ("да", "yes", "ага", "согласен", "беру"):
            self.bribed_by_liam = True
            if self.trust.get("техник", 0) > 0:
                self.trust["техник"] = min(3, self.trust["техник"] + 1)
            if self.trust.get("техник", 0) > 0:
                self.trust["техник"] = min(3, self.trust["техник"] + 1)
            self.beep()
            print("\n" + "=" * 55)
            self.print_slow("💰 Вы молча киваете и забираете увесистый пакет с хрустящими купюрами. Лиам криво усмехается, бросает короткое «Умный выбор, шеф» и растворяется в полумраке служебного коридора.")
            self.print_slow("🚶 С тяжёлой сумкой наличных вы автоматически выходите из серверной и направляетесь в приёмную. За стеклянной стойкой ресепшена вас с тревогой и надеждой встречает Эмили.")
            self.current_location = "приемная"
            print(self.locations["приемная"]["desc"])

            print("\n" + "-" * 55)
            self.print_slow("👩 Эмили поднимает на вас усталые, полные ожидания глаза и тихо спрашивает:")
            self.print_slow("👩 'Детектив... как ваши дела и как продвигается следствие? Неужели вам удалось найти того, кто это сделал?'")
            has_flash = "флешка_расшифрована" in self.discovered_clues
            print("\nВыберите, как ответить Эмили:")
            print("  а) Соврать, что всё в порядке («Всё под контролем, дело закрыто — уходим отсюда»)")
            print("  б) Промолчать и пойти дать показания в суде")
            print("  в) Раскаяться перед ней и честно признаться во взятке")
            if has_flash:
                print("  г) Положить перед ней расшифрованную флешку Вайса и предложить уехать в закат")

            while True:
                prompt_str = "Ваш выбор (а / б / в / г): " if has_flash else "Ваш выбор (а / б / в): "
                ans = input(prompt_str).strip().lower()
                if ans in ("г", "g", "4") or any(w in ans for w in ["закат", "sunset", "увести", "увезти"]):
                    self.sunset_with_emily()
                    return
                if ans in ("а", "a", "1"):
                    print("\n" + "=" * 55)
                    self.print_slow("🕵 Вы мягко улыбаетесь, пряча сумку с деньгами за стойкой: 'Всё в полном порядке, Эмили. Я поймал убийцу, дело закрыто — тебе больше ничего не угрожает.'")
                    self.print_slow("👩 Эмили с огромным облегчением выдыхает и вытирает слёзы: 'Слава богу... Этот кошмар наконец закончился! Спасибо вам огромное, детектив!' Она доверчиво верит каждому вашему слову.")
                    self.print_slow("⚖ Но дело нужно закрыть официально. На следующий день в зале суда, не спрашивая ничьего мнения и игнорируя любые улики, вы хладнокровно выходите к трибуне и указываете пальцем на ошеломлённую Эмили: 'Убийца доктора Радова — секретарь Эмили!'")
                    self.print_slow("👩 Эмили вскрикивает от предательства, пока охрана защёлкивает наручники на её запястьях — суд безоговорочно верит слову ведущего детектива. Лиам в углу зала едва заметно ухмыляется.")
                    if self.trust.get("техник", 0) >= 2:
                        self.print_slow("\n🌃 Поздним вечером вы выходите из здания суда. Улица пуста и спокойна — Лиам счёл вас надёжным партнёром и не стал преследовать.")
                        self.print_slow("🚗 Вы садитесь в свою машину с полмиллионом долларов Лиама на счетах и в одиночку уезжаете в закат, навсегда похоронив правду о невиновной девушке.")
                        print("\n⚡ КОНЦОВКА 4: ИДЕАЛЬНАЯ СДЕЛКА С ДЬЯВОЛОМ (ПОДСТАВА ЭМИЛИ И ПОБЕГ)")
                        self.achievements.add("🐍 Холодный расчёт (Подставить Эмили в суде после взятки Лиама)")
                        self.show_end_screen()
                        return
                    else:
                        self.print_slow("\n🌃 Вы выходите из здания суда в промозглую ночную темноту — где-то там за конвойным фургоном невиновную Эмили увозят в тюрьму по вашему слову.")
                        self.print_slow("📱 Внезапно ваш смартфон вспыхивает красным: по экрану бегут строки удалённого взлома. Доверия к вам у Лиама нет — на допросах вы слишком сильно на него давили, и он решил убрать опасного свидетеля. Оффшорные счета обнуляются до нуля.")
                        self.print_slow("🔪 Прежде чем вы успеваете потянуться за кобурой, из сырой тени переулка скользит силуэт. Ледяная сталь обжигает бок — Лиам одним выверенным движением полосует вас ножом и растворяется в шуме дождя...")
                        print("\n⚡ КОНЦОВКА 7: ХОЛОДНАЯ СТАЛЬ И ПУСТЫЕ СЧЕТА (МЕСТЬ ЛИАМА)")
                        self.achievements.add("🗡 Цена недоверия (Быть преданным Лиамом после сделки при низком доверии)")
                        self.show_end_screen()
                        return
                elif ans in ("б", "b", "2"):
                    print("\n" + "=" * 55)
                    self.print_slow("🤐 Вы тяжело молчите, отводя взгляд от её доверчивых глаз, и сжимаете ручку сумки с деньгами Лиама.")
                    self.print_slow("👩 Эмили растерянно опускает руки: 'Я... я поняла. Вы не можете говорить сейчас. Вы идёте в зал суда?'")
                    self.print_slow("⚖ Вы молча киваете, поправляете плащ и направляетесь в зал заседаний, чтобы дать официальные показания...")
                    self.accuse()
                    return
                elif ans in ("в", "v", "3"):
                    print("\n" + "=" * 55)
                    self.print_slow("😔 Вы опускаете голову и с глухим стуком ставите сумку с пачками долларов прямо на стеклянную стойку перед Эмили.")
                    evidence_phrase = "у меня есть лог его разряда через смарт-часы" if source == "часы" else "у меня есть запись с камер"
                    self.print_slow(f"🕵 'Прости меня, Эмили... Я не смог устоять. Убийца — техник Лиам, {evidence_phrase}, но я только что взял у него полмиллиона за молчание. Я продал свою честь.'")
                    self.print_slow("👩 Эмили замирает, глядя то на деньги, то в ваши полные боли глаза. По её щеке катится слеза: 'Но вы вернулись... Вы не сбежали с ними, детектив.'")
                    self.print_slow("📞 Вы достаёте телефон, передаёте улики убийства в прокуратуру и сами вызываете отдел внутренних расследований. Через полчаса на ваших запястьях защёлкиваются наручники за получение взятки в особо крупном размере.")
                    self.print_slow("⚖ Суд приговорил вас к реальному сроку, но учёл явку с повинной и помощь в поимке настоящего убийцы. Все эти годы Эмили не забывала вас — она регулярно приходила на свидания, носила передачи и писала тёплые письма.")
                    self.print_slow("🌅 В солнечное утро вашего освобождения у тяжёлых ворот тюрьмы вас ждала именно она — с робкой, счастливой улыбкой. Прошлые ошибки оплачены сполна, совесть чиста, и впереди у вас двоих началась спокойная, прекрасная новая жизнь.")
                    print("\n⚡ КОНЦОВКА 6: ИСКУПЛЕНИЕ И НОВАЯ ЖИЗНЬ (РАСКАЯНИЕ, ТЮРЬМА И ВСТРЕЧА С ЭМИЛИ)")
                    self.achievements.add("⛓ Чистая совесть и верное сердце (Раскаяться перед Эмили, отсидеть срок и начать с ней новую жизнь)")
                    self.show_end_screen()
                    return
                else:
                    print("Пожалуйста, введите букву: а, б или в.")
        else:
            self.print_slow("👮 Вы холодно захлопываете крышку сумки: 'Оставь деньги при себе, Лиам. Мы встретимся в суде.' Техник зло сжимает зубы и отходит в угол серверной.")

    def accuse(self):
        print("\n🚨 [ФИНАЛЬНЫЙ СУД]: Вы созываете всех в приемной.")
        raw_suspect = input("Кого вы официально обвиняете? (директор / секретарь / техник): ").strip().lower().replace("ё", "е")
        suspect_aliases = {
            "вайс": "директор", "вайса": "директор", "директора": "директор", "босс": "директор", "шеф": "директор",
            "эмили": "секретарь", "секретаря": "секретарь", "секретаршу": "секретарь", "секретарша": "секретарь", "девушка": "секретарь",
            "лиам": "техник", "лиама": "техник", "техника": "техник", "сисадмин": "техник", "инженер": "техник",
        }
        if raw_suspect in suspect_aliases:
            suspect = suspect_aliases[raw_suspect]
        else:
            suspect = raw_suspect
            best_s, best_s_ratio = suspect, 0.0
            for cand_s in ("директор", "секретарь", "техник"):
                r = SequenceMatcher(None, raw_suspect, cand_s).ratio()
                if r >= 0.75 and r > best_s_ratio:
                    best_s_ratio = r
                    best_s = cand_s
            suspect = best_s
        raw_motive = input("Каков был мотив? (шпионаж / месть / деньги / скрытие_улик): ").strip().lower().replace("ё", "е")
        clean_motive = raw_motive.replace(" ", "_")
        for prefix in ("за_", "из_за_", "из-за_", "ради_", "по_", "в_"):
            if clean_motive.startswith(prefix):
                clean_motive = clean_motive[len(prefix):]
        motive_stems = {
            "деньг": "деньги", "денег": "деньги", "деньгами": "деньги", "бабки": "деньги", "нажива": "деньги",
            "шпионаж": "шпионаж", "шпион": "шпионаж",
            "мест": "месть", "ревность": "месть",
            "скрытие_улик": "скрытие_улик", "скрыть_улики": "скрытие_улик", "сокрытие": "скрытие_улик",
        }
        motive = clean_motive
        for key, canonical in motive_stems.items():
            if clean_motive.startswith(key):
                motive = canonical
                break
        else:
            valid_motives = ["деньги", "шпионаж", "месть", "скрытие_улик"]
            best_motive, best_ratio = motive, 0.0
            for vm in valid_motives:
                ratio = SequenceMatcher(None, clean_motive, vm).ratio()
                if ratio >= 0.8 and ratio > best_ratio:
                    best_ratio = ratio
                    best_motive = vm
            motive = best_motive
        print("\n" + "=" * 50)
        print("🕵 [ВАШЕ ФИНАЛЬНОЕ ВЫСТУПЛЕНИЕ В СУДЕ]:")

        if getattr(self, "bribed_by_liam", False):
            if suspect == "секретарь":
                print("\n" + "-" * 55)
                self.print_slow("⚖ Вы выходите к трибуне, пряча глаза от Эмили, и холодно указываете на неё пальцем: 'Убийца доктора Радова — секретарь Эмили.'")
                self.print_slow("👩 Эмили вскрикивает в ужасе, пока охрана надевает на неё наручники. Лиам в углу зала едва заметно ухмыляется — сделка соблюдена.")
                if self.trust.get("техник", 0) >= 2:
                    self.print_slow("\n🌃 Поздним вечером вы выходите из здания суда. Улица пуста и спокойна — Лиам счёл вас надёжным партнёром и не стал преследовать.")
                    self.print_slow("🚗 Вы садитесь в свою машину с полмиллионами долларов на счетах и спокойно уезжаете из города в новую, безбедную жизнь, навсегда похоронив правду о невиновной девушке.")
                    print("\n⚡ КОНЦОВКА 4: ИДЕАЛЬНАЯ СДЕЛКА С ДЬЯВОЛОМ (ПОДСТАВА ЭМИЛИ И ПОБЕГ)")
                    self.achievements.add("🐍 Холодный расчёт (Подставить Эмили в суде после взятки Лиама)")
                    self.show_end_screen()
                    return
                else:
                    self.print_slow("\n🌃 Вы выходите из здания суда в промозглую ночную темноту. Дождь смывает со ступеней следы дня, но не груз с вашей совести — где-то там, за конвойным фургоном, невиновную Эмили увозят в тюрьму по вашему слову.")
                    self.print_slow("📱 Внезапно ваш смартфон вибрирует и вспыхивает красным: по экрану бегут строки удалённого взлома. Доверия к вам у Лиама нет — на допросах вы слишком сильно на него давили, и он решил не оставлять опасного свидетеля в живых. На ваших глазах цифры на оффшорных счетах обнуляются до нуля.")
                    self.print_slow("🔪 Прежде чем вы успеваете потянуться за кобурой, из сырой тени переулка скользит силуэт. Ледяная сталь обжигает бок — Лиам одним выверенным движением полосует вас ножом и спокойно растворяется в шуме дождя, унося с собой и свободу, и чертежи «Омеги».")
                    self.print_slow("Вы оседаете коленями на холодный мокрый асфальт. В горле горчит кровь, в голове гудит страшная ясность: невинная девушка за решёткой, убийца на воле, деньги испарились, а честь продана за пустоту. Вместе с последним ударом сердца ночной дождь забирает и вашу жизнь...")
                    print("\n⚡ КОНЦОВКА 7: ХОЛОДНАЯ СТАЛЬ И ПУСТЫЕ СЧЕТА (МЕСТЬ ЛИАМА)")
                    self.achievements.add("🗡 Цена предательства (Потерять все счета и погибнуть от руки Лиама после взятки)")
                    self.show_end_screen()
                    return
            else:
                print("⚡ КОНЦОВКА 8: ПРОВАЛ ДВОЙНОГО АГЕНТА")
                self.print_slow("Вы попытались нарушить сделку и обвинить другого человека после того, как взяли деньги Лиама!")
                self.print_slow("Лиам тут же передаёт прокурору скрытую запись из серверной, где вы забираете сумку с наличными. Вас арестовывают прямо в зале суда за коррупцию и сокрытие улик.")
                self.achievements.add("🚓 Пойман с поличным (Нарушить сделку с Лиамом в суде)")
                self.show_end_screen()
                return

        if self.camera_branch_active and self.camera_restored and suspect == "техник":
            print("⚡ КОНЦОВКА 2: СЕКРЕТНАЯ ЗАПИСЬ (ИСТИННЫЙ ЗАГОВОР)")
            print("Вы включаете восстановленную запись с камер. Экран показывает коридор в 21:58.\nНа видео отчётливо видно, как ЛИАМ прячет пустую ампулу из-под цианида — он подлил яд в чашку Радова, а в 22:01 добил его разрядом тока через взломанные смарт-часы, чтобы учёный не успел нажать тревожную кнопку!\nЛиам застывает в шоке. Вы в одиночку раскрыли синдикат промышленного шпионажа и получаете высшую государственную награду.")
            self.achievements.add("👁 Всевидящее око (Открыть секретную концовку)")
            self.show_end_screen()
            return

        if len(self.discovered_clues) <= 2:
            print("⚡ КОНЦОВКА 12: СУДЕБНЫЙ РАЗГРОМ (ПОЛНЫЙ ПРОВАЛ И КЛЕВЕТА)")
            print("Вы привели подозреваемых в суд, имея на руках всего пару разрозненных догадок.")
            print("Адвокаты корпорации не просто разбивают вашу позицию в пух и прах, они мгновенно")
            print("подают встречный иск за фабрикацию дела и подрыв деловой репутации!")
            print("Судья выносит вердикт: лишить вас лицензии. Вас заковывают в наручники прямо в зале суда.")
            self.achievements.add("⚖ Жертва бюрократии (Арест за клевету и нехватку улик)")
            self.show_end_screen()
            return

        if suspect == "техник" and motive in ["деньги", "шпионаж"] and "способ_убийства" in self.discovered_clues:
            print("⚡ КОНЦОВКА 1: БЕЗУПРЕЧНЫЙ ДЕТЕКТИВ (ЗОЛОТОЙ ФИНАЛ)")
            print("Вы швыряете на стол смарт-часы Радова и восстанавливаете всю картину по секундам:\nв 21:58 Лиам подлил цианид в чашку Радова, а когда отравленный учёный потянулся к тревожной кнопке — добил его в 22:01 высоковольтным разрядом через взломанный ремешок часов, пытаясь замаскировать яд под замыкание.\nПрижатый к стенке техническими логами, Лиам сознаётся в убийстве по заказу конкурентов. Дело раскрыто блестяще!")
            self.achievements.add("🏆 Шерлок (Идеальный финал без использования камер)")
        elif suspect == "директор" and motive == "месть" and "любовное_письмо" in self.discovered_clues:
            print("⚡ КОНЦОВКА 9: КОРПОРАТИВНЫЙ КОЗЁЛ ОТПУЩЕНИЯ")
            print("Вы обвиняете директора Вайса на основании любовного письма секретаря. Вайс отправляется в тюрьму.\nНо настоящий убийца (Лиам) улетает из страны с чертежами. Вы поймали не того.")
            self.achievements.add("💌 Жертва романтики (Попасться на ложную улику-обманку)")
        elif self.camera_branch_active and not self.camera_restored:
            print("⚡ КОНЦОВКА 10: ТУПИК СЛЕДСТВИЯ")
            print("Вы заблокировали себя в серверной, сломали терминал камер и выдвинули обвинения наобум.\nВас отстраняют за провал технической экспертизы.")
            self.show_end_screen()
            return
        else:
            print("⚡ КОНЦОВКА 11: СУДЕБНЫЙ РАЗГРОМ")
            print("У вас нет прямых технических доказательств связи подозреваемого с убийством.")
            print("Адвокаты уничтожают ваши косвенные обвинения в суде. Настоящий убийца на свободе, а вы уволены.")
        self.show_end_screen()

    def show_end_screen(self):
        print("\n" + "=" * 20 + " КОНЕЦ ИГРЫ " + "=" * 20)

        if self.asked_bad_questions > 4:
            self.achievements.add("🤡 Профан (Задать более 4 глупых вопросов на допросе)")
        if len(self.inventory) == 0:
            self.achievements.add("🚫 Чистые руки (Завершить игру, не взяв ни одного физического предмета)")

        total_clues_found = len(self.discovered_clues)
        effective_total = self.total_clues_count if self.camera_branch_active else (self.total_clues_count - 1)
        completion_rate = int((total_clues_found / max(1, effective_total)) * 100)
        completion_rate = min(100, completion_rate)

        if completion_rate >= 80 and self.asked_bad_questions == 0:
            profile = "ГЕНИЙ ДЕДУКЦИИ (Абсолютный аналитический ум)"
        elif completion_rate >= 50 and self.asked_bad_questions < 3:
            profile = "ОПЫТНЫЙ СЛЕДОВАТЕЛЬ (Крепкий профессионал)"
        else:
            profile = "ПОЗОР ПОЛИЦИИ (Хаотичные догадки и тыканье пальцем в небо)"

        print("\n📊 [АНАЛИТИЧЕСКИЙ ОТЧЕТ РАССЛЕДОВАНИЯ]:")
        print(f"  • Раскрытие дела:.......... {completion_rate}% ({total_clues_found}/{self.total_clues_count} значимых зацепок)")
        print(f"  • Затрачено времени:....... {self.turns} шагов")
        print(f"  • Ошибок на допросах:...... {self.asked_bad_questions} глупых вопросов")
        print(f"  • Выпито кофе:............. {self.coffee_drunk} чашек")
        print(f"  • Сделано перекуров:....... {self.smoke_breaks} раз")
        print(f"  • Профиль детектива:....... {profile}")

        if self.achievements:
            print("\n🏆 ОТКРЫТЫЕ ДОСТИЖЕНИЯ:")
            for ach in self.achievements:
                print(f"  * {ach}")
        else:
            print("\nВы не заработали ни одного особого достижения в этом прохождении.")

        self.running = False
        sys.exit(0)

    def parse_command(self, user_input):
        text = user_input.lower().replace("ё", "е").strip()
        if not text:
            return None, None

        single = text.strip(",.?!:;- ")
        if single in {"труп", "тело"}:
            print("💀 Вы внимательно смотрите на тело доктора Радова. Оно всё ещё лежит здесь. Нужно какое-то конкретное действие (осмотреть, обыскать).")
            return None, None

        if single in {
            "радов", "покойник",
            "окно", "подоконник",
            "сейф", "документы", "бумаги",
            "секретарь", "эмили",
            "директор", "вайс",
            "техник", "лиам",
            "терминал", "часы", "записка",
            "флешка", "парик", "ампула", "письмо", "журнал", "ворс", "стол",
        }:
            return "осмотреть", single

        garbage_words = {"в", "на", "к", "про", "о", "об", "пожалуйста", "быстро", "мне", "ты", "нужно", "давай", "хочу"}
        words = [w.strip(",.?!:;-") for w in text.split() if w.strip(",.?!:;-") and w.strip(",.?!:;-") not in garbage_words]

        if not words:
            return None, None

        # Команда "показать [предмет] [персонажу]"
        show_verbs = {
            "показать", "покажи", "показывай", "показывать",
            "предъяви", "предъявить", "предъявляй", "предъявлять",
            "продемонстрируй", "продемонстрировать", "предоставь", "предоставить",
            "выложи", "выложить", "show", "present"
        }
        if words[0] in show_verbs:
            rest = words[1:]
            person_map = {
                "эмили": "секретарь", "секретарь": "секретарь", "секретарю": "секретарь", "секретаря": "секретарь",
                "секретарша": "секретарь", "секретарше": "секретарь", "секретаршу": "секретарь", "секретарши": "секретарь",
                "вайс": "директор", "вайсу": "директор", "вайса": "директор", "директор": "директор", "директору": "директор", "директора": "директор",
                "босс": "директор", "боссу": "директор", "босса": "директор",
                "лиам": "техник", "лиаму": "техник", "лиама": "техник", "техник": "техник", "технику": "техник", "техника": "техник",
                "сисадмин": "техник", "сисадмину": "техник", "сисадмина": "техник",
            }
            found_person = None
            topic_words = []
            for w in rest:
                if w in person_map:
                    if not found_person:
                        found_person = person_map[w]
                else:
                    topic_words.append(w)
            if not found_person and topic_words:
                loc_to_npc_show = {"приемная": "секретарь", "офис_директора": "директор", "серверная": "техник"}
                found_person = loc_to_npc_show.get(self.current_location)
            if found_person and topic_words:
                raw_topic = "_".join(topic_words)
                resolved_topic = raw_topic
                for base_ent, syns in entity_dict.items():
                    if raw_topic == base_ent or raw_topic in syns or (len(topic_words) == 1 and topic_words[0] in syns):
                        resolved_topic = base_ent
                        break
                def _s_show(w):
                    w = w.lower().replace("ё", "е")
                    if len(w) <= 3: return w
                    for suf in ("иями","ями","ами","ого","его","ому","ему","ыми","ими","ую","юю","ая","яя","ое","ее","ой","ей","ом","ем","ым","им","ия","ья","ие","ье","ов","ев","ам","ям","ах","ях","у","ю","а","я","о","е","ы","и","ь"):
                        if w.endswith(suf) and len(w) - len(suf) >= 3: return w[:-len(suf)]
                    return w
                if resolved_topic == raw_topic:
                    raw_stem = " ".join(_s_show(p) for p in topic_words)
                    for base_ent, syns in entity_dict.items():
                        if any(" ".join(_s_show(x) for x in s.replace("_", " ").split()) == raw_stem for s in [base_ent] + list(syns)):
                            resolved_topic = base_ent
                            break
                return "спросить", [found_person, resolved_topic]
            print("❌ Кому и что именно вы хотите показать? Например: 'показать флешка_расшифрована эмили' или 'покажи записка секретарь'.")
            return None, None

        # Перехват вопросов о сроке работы / стаже персонажей
        work_stems = ("как долго", "давно ли", "давно тут", "давно здесь", "сколько лет", "сколько месяцев", "сколько времени", "стаж", "устроил", "начал работ")
        if ("работ" in text and any(ws in text for ws in ("долго", "давно", "сколько", "лет", "месяц", "год", "времен"))) or any(ws in text for ws in ("стаж", "устроил", "когда начал")):
            target_npc = None
            if any(w in text for w in ("эмили", "секретар")):
                target_npc = "секретарь"
            elif any(w in text for w in ("вайс", "директор")):
                target_npc = "директор"
            elif any(w in text for w in ("лиам", "техник")):
                target_npc = "техник"
            else:
                loc_to_npc = {"приемная": "секретарь", "офис_директора": "директор", "серверная": "техник"}
                target_npc = loc_to_npc.get(self.current_location)
            if target_npc:
                return "спросить", [target_npc, "стаж_работы"]

        # Перехват естественных фраз открытия сейфа / применения селфи к биометрическому сканеру
        safe_verbs = ("открой", "открыть", "вскрой", "вскрыть", "разблокир", "сканир", "прилож", "использ", "поднес", "покажи", "показать", "активир")
        if any(v in text for v in safe_verbs):
            if any(k in text for k in ("сейф", "сканер", "сетчатк")):
                return "осмотреть", "сейф"
            photo_verbs = ("сфотк", "сфотограф", "зафотк", "сфотай", "сфотать", "щелкн", "запечатл", "сделай фото", "сделать фото", "сделай снимок", "сделать снимок")
            npc_addressed = any(n in text for n in ("вайсу", "директору", "боссу", "эмили", "секретар", "лиаму", "технику"))
            if self.current_location == "офис_директора" and not npc_addressed and not any(pv in text for pv in photo_verbs) and any(k in text for k in ("селфи", "фото", "глаз", "телефон", "смартфон")):
                return "осмотреть", "сейф_вайса"

        # Перехват попыток успокоить или поддержать персонажа
        calm_stems = ("успоко", "утеш", "подбодр", "поддерж", "пожале", "не бойся", "не переживай", "не плачь", "все хорошо", "все будет хорошо")
        if any(cs in text for cs in calm_stems):
            if any(w in text for w in ("вайс", "директор")):
                return "спросить", ["директор", "успокоить"]
            if any(w in text for w in ("лиам", "техник")):
                return "спросить", ["техник", "успокоить"]
            if any(w in text for w in ("эмили", "секретар")) or self.current_location == "приемная":
                return "спросить", ["секретарь", "успокоить"]
            print("🚶 Эмили сейчас за стойкой регистрации в приёмной. Вернитесь в холл, чтобы поговорить с ней.")
            return None, None

        # Перехват вопросов к Эмили о том, почему она напугана
        fear_stems = ("напуган", "испуг", "боиш", "боял", "страх", "паник", "тряс", "нервнич", "дрож")
        emily_mentioned = any(w in text for w in ("эмили", "секретар"))
        if any(fs in text for fs in fear_stems) and (emily_mentioned or self.current_location == "приемная"):
            return "спросить", ["секретарь", "страх"]

        # Особая ветка пожеланий (3 варианта ответа)
        if any(w in text for w in ["пожелать", "пожелал", "пожелаю", "пожелай", "желаю", "желать"]):
            if any(w in text for w in ["труп", "тело", "мертвец", "покойник"]):
                if any(w in text for w in ["спокойной", "ночи", "сна", "баю", "доброй"]):
                    print("🌙 Труп не оценил. Он вообще теперь редко отвечает. Спокойной ночи, труп. Спи крепко. Ты же умеешь.")
                elif any(w in text for w in ["удачи", "успех", "здоров"]):
                    print("🍀 Удача трупу уже не понадобится. А вот тебе — очень. Здоровья ему тоже не надо: он уже вне зоны доставки.")
                else:
                    print("💀 Трупу уже ничего не пожелаешь. Он в другом месте. Пожелай лучше себе — тебе ещё расследование вести.")
            else:
                print("🙏 Пожелание принято. Но в этой лаборатории желания не исполняются — только улики собираются.")
            return None, None

        # Проверка всех пасхалок из game_data.py (включая троллинг "суд")
        for react in TROLL_REACTIONS:
            if any(w in words or (" " in w and w in text) for w in react["words"]):
                if "require" in react and not any(r in text for r in react["require"]):
                    continue
                if "exclude" in react and any(ex in text for ex in react["exclude"]):
                    continue
                print(react["msg"])
                return None, None

        # === УМНАЯ НОРМАЛИЗАЦИЯ ПАДЕЖЕЙ ===
        def norm_ru(s):
            return s.lower().replace("ё", "е").replace("_", " ").strip()

        def stem_ru(s):
            s = norm_ru(s)
            if len(s) <= 3:
                return s
            for suf in ("иями", "ями", "ами", "ого", "ему", "ыми", "ими", "ую", "юю", "ая", "яя", "ое", "ее", "ой", "ей", "ом", "ем", "ым", "им", "ия", "ья", "ие", "ье", "ов", "ев", "ам", "ям", "ах", "ях", "у", "ю", "а", "я", "о", "е", "ы", "и", "ь"):
                if s.endswith(suf) and len(s) - len(suf) >= 3:
                    return s[:-len(suf)]
            return s

        def phrase_stems(text_str):
            return " ".join(stem_ru(part) for part in norm_ru(text_str).split())

        # === 1. ПОИСК КОМАНДЫ (ТОЧНЫЙ -> ПАДЕЖИ -> БЕЗОПАСНЫЙ FUZZY) ===
        detected_cmd = None
        for exact_cmd in ("осмотреться", "интуиция", "читкод", "комбо", "кофе", "покурить", "селфи"):
            if exact_cmd == "селфи":
                explicit_photo = any(w.startswith(("сфотк", "сфотограф", "зафотк", "сфотай", "сфотать", "щелкн", "запечатл")) or w in ("селфи", "фоткать", "фотографировать", "фотографируй") for w in words) or any(p in text for p in ("сделай фото", "сделать фото", "сделай снимок", "сделать снимок", "сними на камеру", "снять на камеру", "сними вайса", "снять вайса", "сними директора", "снять директора"))
                if explicit_photo:
                    detected_cmd = "селфи"
                    break
                if any(w in cmd_dict.get("осмотреть", []) for w in words):
                    continue
            if any(w in cmd_dict.get(exact_cmd, []) for w in words):
                detected_cmd = exact_cmd
                break

        action_verbs = set(cmd_dict.get("осмотреть", [])) | set(cmd_dict.get("обыскать", [])) | set(cmd_dict.get("взять", []))
        has_action_verb = any(w in action_verbs for w in words)

        if not detected_cmd:
            for w in words:
                for base_cmd, syns in cmd_dict.items():
                    if base_cmd == "инвентарь" and has_action_verb:
                        continue
                    if w in syns:
                        detected_cmd = base_cmd
                        break
                if detected_cmd:
                    break

        if not detected_cmd:
            for w in words:
                w_st = stem_ru(w)
                if len(w_st) >= 3:
                    for base_cmd, syns in cmd_dict.items():
                        if base_cmd == "инвентарь" and has_action_verb:
                            continue
                        if any(stem_ru(syn) == w_st for syn in syns if " " not in syn and "_" not in syn):
                            detected_cmd = base_cmd
                            break
                if detected_cmd:
                    break

        DANGEROUS_CMDS = {"обвинить", "выход", "закат", "читкод", "комбо", "редактор"}
        if not detected_cmd:
            best_score = 0.0
            for w in words:
                if len(w) < 6:
                    continue
                for base_cmd, syns in cmd_dict.items():
                    if base_cmd in DANGEROUS_CMDS:
                        continue
                    for syn in syns:
                        if abs(len(w) - len(syn)) > 2:
                            continue
                        score = SequenceMatcher(None, w, syn).ratio()
                        if score >= 0.84 and score > best_score:
                            best_score = score
                            detected_cmd = base_cmd

        if detected_cmd == "код" and len(words) > 1:
            detected_cmd = None
        if detected_cmd in ("помощь", "блокнот", "инвентарь", "выход", "обвинить", "осмотреться", "кофе", "покурить", "читкод", "комбо", "интуиция", "код", "сохранить", "загрузить", "редактор", "закат", "селфи"):
            return detected_cmd, None
        # === 2. ПОИСК СУЩНОСТЕЙ (МНОГОСЛОВНЫЕ -> ТОЧНЫЕ -> ПАДЕЖИ -> БЕЗОПАСНЫЙ FUZZY) ===
        entities = []
        used_word_indices = set()

        for span in (3, 2):
            if len(words) >= span:
                for i in range(len(words) - span + 1):
                    if any(idx in used_word_indices for idx in range(i, i + span)):
                        continue
                    phrase = "_".join(words[i:i + span])
                    phrase_sp = " ".join(words[i:i + span])
                    if phrase in entity_dict and phrase not in entities:
                        entities.append(phrase)
                        used_word_indices.update(range(i, i + span))
                        continue
                    for base_ent, syns in entity_dict.items():
                        if phrase in syns or phrase_sp in syns or phrase == base_ent:
                            if base_ent not in entities:
                                entities.append(base_ent)
                            used_word_indices.update(range(i, i + span))
                            break

        for i, w in enumerate(words):
            if i in used_word_indices:
                continue
            for base_ent, syns in entity_dict.items():
                if (w in syns or w == base_ent) and base_ent not in entities:
                    entities.append(base_ent)
                    used_word_indices.add(i)
                    used_word_indices.add(i)

        unused_words = [words[i] for i in range(len(words)) if i not in used_word_indices]
        if detected_cmd and unused_words and words[0] == unused_words[0]:
            unused_words = unused_words[1:]
        if unused_words:
            search_words = unused_words
            candidates = list(search_words)
            for i in range(len(search_words) - 1):
                candidates.append(search_words[i] + " " + search_words[i + 1])

            for cand in candidates:
                c_norm = norm_ru(cand)
                c_stem = phrase_stems(c_norm)
                best_ent = None
                best_score = 0.0

                for base_ent, syns in entity_dict.items():
                    for syn in syns:
                        syn_norm = norm_ru(syn)
                        syn_stem = phrase_stems(syn_norm)

                        if c_stem == syn_stem and len(c_stem) >= 3:
                            score = 0.98
                        elif len(c_norm) >= 6 and len(syn_norm) >= 6 and abs(len(c_norm) - len(syn_norm)) <= 2:
                            score = SequenceMatcher(None, c_stem, syn_stem).ratio()
                        else:
                            continue

                        if score >= 0.84 and score > best_score:
                            best_score = score
                            best_ent = base_ent

                if best_ent and best_ent not in entities:
                    entities.append(best_ent)

        # === КОНТЕКСТНАЯ СОРТИРОВКА СУЩНОСТЕЙ ПОД КОМАНДУ ===
        all_locs = set(self.locations.keys())
        all_npcs = {"директор", "секретарь", "техник"}

        if detected_cmd == "идти":
            ent_to_loc = {
                "секретарь": "приемная", "журнал_посетителей": "приемная", "записка": "приемная",
                "директор": "офис_директора", "сейф_вайса": "офис_директора", "стол": "офис_директора",
                "любовное_письмо": "офис_директора", "ампула_противоядия": "офис_директора",
                "техник": "серверная", "терминал": "серверная", "журнал_доступа": "серверная",
                "смарт_часы": "серверная", "запись_камер": "серверная",
                "труп": "место_преступления", "сейф": "место_преступления", "окно": "место_преступления",
                "документы": "место_преступления", "чертежи_омега": "место_преступления", "серый_ворс": "место_преступления",
            }
            if entities:
                locs_found = [e for e in entities if e in all_locs]
                if not locs_found:
                    mapped = [ent_to_loc[e] for e in entities if e in ent_to_loc]
                    if mapped:
                        entities = mapped + entities
                else:
                    entities = locs_found + [e for e in entities if e not in locs_found]
            if not entities or entities[0] not in all_locs:
                stem_to_loc = {
                    "эмил": "приемная", "секретар": "приемная", "посетител": "приемная", "записк": "приемная",
                    "вайс": "офис_директора", "директор": "офис_директора", "стол": "офис_директора", "письм": "офис_директора", "ампул": "офис_директора",
                    "лиам": "серверная", "техник": "серверная", "терминал": "серверная", "сервер": "серверная", "камер": "серверная", "час": "серверная",
                    "радов": "место_преступления", "труп": "место_преступления", "покойник": "место_преступления", "сейф": "место_преступления", "окн": "место_преступления", "чертеж": "место_преступления",
                }
                for w in words:
                    for st, target_l in stem_to_loc.items():
                        if st in w:
                            entities = [target_l]
                            break
                    if entities and entities[0] in all_locs:
                        break

        elif detected_cmd == "спросить":
            loc_to_npc = {"приемная": "секретарь", "офис_директора": "директор", "серверная": "техник"}
            raw_tokens = [t.strip(",.?!:;-") for t in text.split() if t.strip(",.?!:;-")]
            npc_tokens = {
                "эмили": "секретарь", "секретарь": "секретарь", "секретаря": "секретарь", "секретарю": "секретарь", "секретаре": "секретарь", "секретарша": "секретарь", "секретаршу": "секретарь", "секретарши": "секретарь",
                "вайс": "директор", "вайса": "директор", "вайсу": "директор", "вайсе": "директор", "директор": "директор", "директора": "директор", "директору": "директор", "директоре": "директор", "босс": "директор", "босса": "директор",
                "лиам": "техник", "лиама": "техник", "лиаму": "техник", "лиаме": "техник", "техник": "техник", "техника": "техник", "технику": "техник", "технике": "техник", "сисадмин": "техник", "сисадмина": "техник",
            }
            target_npc = None
            topic_npc = None
            for idx, tok in enumerate(raw_tokens):
                if tok in npc_tokens:
                    prev_tok = raw_tokens[idx - 1] if idx > 0 else ""
                    if prev_tok in {"про", "о", "об", "насчет"}:
                        topic_npc = npc_tokens[tok]
                    elif prev_tok in {"у", "к", "с"} or not target_npc:
                        if not target_npc:
                            target_npc = npc_tokens[tok]
                        elif not topic_npc:
                            topic_npc = npc_tokens[tok]
                    else:
                        if not topic_npc:
                            topic_npc = npc_tokens[tok]
            if not target_npc and topic_npc and self.current_location in loc_to_npc:
                target_npc = loc_to_npc[self.current_location]
            if target_npc and topic_npc:
                return "спросить", [target_npc, topic_npc]
            if entities:
                npcs_found = [e for e in entities if e in all_npcs]
                others = [e for e in entities if e not in all_npcs and e not in all_locs]
                if target_npc:
                    if others:
                        return "спросить", [target_npc, others[0]]
                    return "спросить", [target_npc, "неизвестно"]
                if npcs_found:
                    if len(npcs_found) >= 2:
                        return "спросить", [npcs_found[0], npcs_found[1]]
                    if others:
                        if self.current_location in loc_to_npc and loc_to_npc[self.current_location] != npcs_found[0]:
                            return "спросить", [loc_to_npc[self.current_location], npcs_found[0]]
                        return "спросить", [npcs_found[0], others[0]]
                    return "спросить", [npcs_found[0], "неизвестно"]
            if "сейф" in entities:
                if any(w in text for w in ("радов", "код", "записк")):
                    entities = ["сейф_радова" if e == "сейф" else e for e in entities]
                elif any(w in text for w in ("его", "ее", "свой", "твой", "ваш", "биометр", "сетчат", "личн")):
                    entities = ["сейф_вайса" if e == "сейф" else e for e in entities]
            if len(entities) >= 2:
                return "спросить", entities[:2]
            if len(entities) == 1:
                if self.current_location in loc_to_npc and entities[0] not in all_npcs:
                    return "спросить", [loc_to_npc[self.current_location], entities[0]]
                return "спросить", [entities[0], "неизвестно"]
            return "спросить", None

        elif detected_cmd in ("осмотреть", "взять") and entities:
            loc_objs = self.locations.get(self.current_location, {}).get("objects", [])
            priority = []
            for ent in entities:
                if (
                    ent in loc_objs
                    or ent in self.inventory
                    or (self.current_location == "приемная" and ent == "записка")
                ):
                    priority.append(ent)
            if priority:
                entities = priority + [e for e in entities if e not in priority]

        if detected_cmd:
            return detected_cmd, entities if entities else None

        return None, None

    def show_available_paths(self):
        current = self.current_location
        readable_names = {
            "место_преступления": "МЕСТО ПРЕСТУПЛЕНИЯ",
            "офис_директора": "ОФИС ДИРЕКТОРА",
            "серверная": "СЕРВЕРНАЯ",
            "приемная": "ПРИЕМНАЯ"
        }
        available = [loc for loc in readable_names if loc != current]
        print("\n🚶 [НАВИГАЦИЯ ПО ЛАБОРАТОРИИ]:")
        print(f"Вы находитесь в: {readable_names[current]}")
        print("Вы можете свободно перейти в любую локацию:")
        for room in available:
            print(f"  * {readable_names[room]}")
        print()

    def play(self):
        if os.name == "nt":
            os.system("")
        print("==================================================")
        print("🕵 ДОБРО ПОЖАЛОВАТЬ В ХАРДКОРНЫЙ КВАНТОВЫЙ ДЕТЕКТИВ! 🕵")
        print("====================================================")
        print("📜 ПРАВИЛО СЫЩИКА: То, что не бросилось в глаза сразу — это улика.")
        print("   Всё, что пытались спрятать, бьёт по нервам виновных. Не спеши")
        print("   выкладывать козыри на допросе раньше времени — лишний вопрос")
        print("   может навсегда закрыть перед тобой дверь... или стоить жизни.")
        print("----------------------------------------------------")
        print(self.locations[self.current_location]["desc"])
        self.show_available_paths()

        while self.running:
            try:
                print("-" * 50)
                user_input = input("> ").strip()
                if not user_input:
                    continue

                cmd, arg = self.parse_command(user_input)

                if not cmd:
                    print("🤖 Я не совсем понял фразу. Попробуйте перефразировать (или введите 'помощь').")
                    continue

                if cmd == "сохранить":
                    self.generate_save_code()
                    continue
                elif cmd == "загрузить":
                    self.load_save_code()
                    continue

                if cmd == "код":
                    code_input = input("Введите секретный код: ").strip()
                    if code_input == "2013":
                        self.secret_code_unlocked = True
                        print("🔓 СЕКРЕТНЫЙ КОД ПРИНЯТ! Теперь вам доступны скрытые команды в меню 'помощь'.")
                    else:
                        print("❌ Неверный код.")
                    continue

                if cmd in ["кофе", "покурить", "читкод", "комбо", "интуиция"]:
                    if cmd == "читкод":
                        self.beep()
                        print("🔮 СЕКРЕТНАЯ ПАСХАЛКА: Вы взломали матрицу игры! Доверие всех подозреваемых восстановлено до 3/3.")
                        for person in self.trust:
                            self.trust[person] = 3
                    elif cmd == "комбо":
                        self.beep()
                        print("🎒 ЧИТ-КОД ОДОБРЕН: В инвентарь добавлены все предметы актуальной версии, собраны все улики и активированы нужные флаги!")
                        self.inventory.update(["код_от_сейфа", "записка", "флешка_вайса", "смарт_часы", "ампула_противоядия", "чертежи_омега", "селфи_вайса", "парик_вайса", "серый_ворс", "чашка_чая"])
                        self.discovered_clues.update(["цианид", "серый_ворс", "визит_лиама", "способ_убийства", "любовное_письмо", "запись_камер", "документы_радова", "флешка_расшифрована", "журнал_доступа"])
                        self.camera_branch_active = True
                        self.camera_restored = True
                        self.camera_unlocked = True
                        self.safe_opened = True
                        self.emily_note_discussed = True
                    elif cmd == "кофе":
                        self.coffee_drunk += 1
                        if self.coffee_drunk >= 5:
                            self.death_scene("кофеин")
                        elif self.coffee_drunk == 1:
                            print("☕ Вы делаете глоток обжигающего горького кофе. Внутри разливается тяжёлое тепло: сколько таких ночей уже было — чужие кабинеты, тиканье часов и вечное чувство, что ты остаёшься один на один с чужой бедой, когда все вокруг давно спят.")
                        elif self.coffee_drunk == 2:
                            print("☕ Вторая чашка обжигает горло. Вы смотрите в тёмное стекло: за глянцевыми стенами и миллионами на счетах всегда прячется одна и та же пустота — страх, жадность и готовность предать ближнего ради тишины.")
                        elif self.coffee_drunk == 3:
                            print("☕ Третья чашка остывает в ладонях быстрее, чем хотелось бы. Вы ловите своё отражение в тёмном окне: помятый плащ, усталые глаза человека, который разучился верить людям на слово и везде ищет двойное дно — даже там, где хочется просто поверить.")
                        else:
                            print("☕ Четвёртая чашка. В груди глухо ноет та самая старая привычка — брать чужую боль на собственные плечи, будто от этого станет легче мёртвым или честнее живым. Город за окном молчит, и вы понимаете, что домой сегодня вернётесь совсем другим человеком.")
                    elif cmd == "покурить":
                        if self.smoke_breaks >= 5:
                            print("🚭 Вы машинально лезете в карман плаща за сигаретой, но нащупываете только пустую смятую пачку. На сегодня никотина хватит, детектив!")
                        else:
                            self.smoke_breaks += 1
                            left = 5 - self.smoke_breaks
                            personal_thoughts = [
                                "💭 Мысль: 'Очередной ночной вызов, остывший кофе в бумажном стаканчике и плащ, насквозь пропитавшийся табаком и сыростью. Иногда кажется, что этот город спит только тогда, когда я на дежурстве.'",
                                "💭 Мысль: 'Врач уже полгода грозится отобрать у меня значок за этот табак, а я всё равно таскаю в кармане мятую пачку. Привычка хуже привязанности — с ней хотя бы не споришь в три часа ночи.'",
                                "💭 Мысль: 'Забавно устроена служба: люди годами прячут свои тайны за стальными дверями и паролями, а потом один случайный взгляд или забытая мелочь рассыпает всю их конструкцию как карточный домик.'",
                                "💭 Мысль: 'Пора бы после этого дела взять пару дней отпуска, выключить рацию и просто выспаться без звонков посреди ночи... Хотя кого я обманываю — к утру всё равно потянет обратно в участок.'",
                                "💭 Мысль: 'Дым медленно тает под холодными лампами коридора. Как бы ни закончилась эта ночь, главное — не врать самому себе, когда смотришь в зеркало после закрытия папки.'",
                            ]
                            if self.smoke_breaks == 1:
                                print(f"🚬 Вы достаёте из мятой пачки первую сигарету, щёлкаете зажигалкой и смотрите в окно на серый двор (осталось сигарет: {left}/5).")
                                if "серый_ворс" in self.discovered_clues or self.turns > 4:
                                    print(personal_thoughts[0])
                                else:
                                    print("💭 Мысль: 'Сквозняк тут гуляет нешуточный. Если у окна в лаборатории были мелкие следы, их сдует за считанные минуты — проверять надо в первую очередь.'")
                            elif self.smoke_breaks == 2:
                                print(f"🚬 Вы глубоко затягиваетесь, выпуская струйку дыма к потолку (осталось сигарет: {left}/5).")
                                if "записка" in self.inventory:
                                    print(personal_thoughts[1])
                                else:
                                    print("💭 Мысль: 'Эмили дрожит как осиновый лист, но на хладнокровную убийцу не похожа. Зато в такой панике человек легко может выронить что-то важное прямо у себя на стойке.'")
                            elif self.smoke_breaks == 3:
                                print(f"🚬 Вы стряхиваете пепел, прислушиваясь к гулу вентиляции (осталось сигарет: {left}/5).")
                                if "флешка_вайса" in self.inventory and ("ампула_противоядия" in self.inventory or "цианид" in self.discovered_clues):
                                    print(personal_thoughts[2])
                                else:
                                    print("💭 Мысль: 'Директор Вайс слишком печётся о репутации и акциях. В его кабинете наверняка припрятаны личные бумаги и защита на случай диверсии, а в сейфе Радова может лежать ключ ко всей бухгалтерии корпорации.'")
                            elif self.smoke_breaks == 4:
                                print(f"🚬 Вы закуриваете предпоследнюю сигарету, щурясь от едкого дыма (осталась последняя сигарета: {left}/5).")
                                if "способ_убийства" in self.discovered_clues and "флешка_расшифрована" in self.discovered_clues:
                                    print(personal_thoughts[3])
                                else:
                                    print("💭 Мысль: 'Ниточки тянутся в серверную. Журнал посетителей покажет, кто заходил к Радову последним, а местный терминал умеет не только проверять гаджеты и камеры, но и вытаскивать стёртые сектора с флешек.'")
                            elif self.smoke_breaks == 5:
                                print(f"🚬 Вы вытряхиваете из пачки последнюю, пятую сигарету и сминаете пустую картонку в кулаке (осталось сигарет: {left}/5).")
                                if {"способ_убийства", "флешка_расшифрована", "визит_лиама"}.issubset(self.discovered_clues):
                                    print(personal_thoughts[4])
                                else:
                                    print("💭 Мысль: 'Пачка пуста. В этом здании у каждого свой скелет в шкафу, но факты не врут. Пора сверить записи в блокноте и решить, чем закончится эта ночь — громким приговором или тихим исчезновением.'")
                                self.achievements.add("🚬 Тяжелый курильщик (Выкурить всю пачку сигарет за одно расследование)")
                    elif cmd == "интуиция":
                        self.beep()
                        print("👁 [АКТИВАЦИЯ ДЕТЕКТИВНОГО ЧУТЬЯ]: Вы сканируете комнату взглядом...")
                        loc = self.current_location
                        if loc == "место_преступления":
                            print("  * труп      -> ⚠ ОПАСНОСТЬ! Присутствует запах цианида (без ампулы антидота вдох смертелен!).")
                            print("  * чашка     -> ⚠ ОПАСНОСТЬ! Опрокинутая чашка со следами цианида (не наклоняться близко без антидота!).")
                            print("  * сейф      -> ⚠ ОПАСНОСТЬ! Скрытая защита, не взламывать грубой силой (нужен 6-значный код).")
                            print("  * окно      -> 🔍 ВНИМАНИЕ! Содержит ворс (исчезнет после 4-го хода). Рама не держит вес человека.")
                            print("  * документы -> ✅ БЕЗОПАСНО. Обычные бумажные файлы и чертежи проекта «Омега».")
                        elif loc == "офис_директора":
                            print("  * стол       -> 🔍 ВНИМАНИЕ! В ящике скрыты ампула противоядия (не пить!) и личные бумаги.")
                            print("  * директор   -> ⚠ ОПАСНОСТЬ! Нервно поглядывает на кнопку охраны. Не злить (но можно сделать селфи!).")
                            print("  * сейф_вайса -> 🔒 ЗАБЛОКИРОВАНО. Биометрический сканер сетчатки (подойдёт крупное фото глаза Вайса).")
                        elif loc == "серверная":
                            print("  * терминал       -> ⚙ ТЕХНО-ВЕТКА! Дешифровка часов Радова, камер и стёртой флешки Вайса.")
                            print("  * техник         -> 🔍 ВНИМАНИЕ! Прижимает к себе сумку. Что-то прячет (нужен повод из журнала).")
                            print("  * журнал_доступа -> ✅ БЕЗОПАСНО. Логи входа в серверную.")
                        elif loc == "приемная":
                            if getattr(self, "emily_calmed", False):
                                print("  * секретарь          -> ✅ СПОКОЙНА. После вашей поддержки Эмили держится уверенно и готова помочь.")
                            else:
                                print("  * секретарь          -> ⚠ ОПАСНОСТЬ! В кармане халата острый предмет (можно успокоить добрым словом). Рядом обронена записка.")
                            print("  * журнал_посетителей -> ✅ БЕЗОПАСНО. Открытая книга учета записей.")
                    continue

                if cmd == "помощь":
                    self.show_help()
                elif cmd == "блокнот":
                    self.show_notebook()
                elif cmd == "осмотреться":
                    print(self.detailed_locations.get(self.current_location, self.locations[self.current_location]["desc"]))
                    print(f"Объекты здесь: {', '.join(self.locations[self.current_location]['objects'])}")
                    self.show_available_paths()
                elif cmd == "идти":
                    if arg:
                        loc_to_go = arg[ 0 ] if isinstance(arg, list) else arg
                        extra_obj = arg[ 1 ] if isinstance(arg, list) and len(arg) > 1 and arg[ 1 ] not in self.locations else None
                        old_loc = self.current_location
                        if loc_to_go == old_loc and extra_obj:
                            print(f"🚶 Вы подходите ближе к объекту...")
                            self.examine_object(extra_obj)
                        else:
                            self.change_location(loc_to_go)
                            if old_loc != self.current_location and (not self.camera_branch_active or self.camera_unlocked):
                                self.show_available_paths()
                            if extra_obj and self.current_location == loc_to_go:
                                print(f"🚶 Вы подходите ближе к объекту...")
                                self.examine_object(extra_obj)
                    else:
                        print("❌ Куда именно вы хотите пойти? Укажите локацию (например, 'иди в серверную').")
                elif cmd == "нажать":
                    if arg:
                        self.press_object(arg)
                    else:
                        print("❌ На что именно вы хотите нажать? (например, 'нажать кнопку').")
                elif cmd == "обыскать":
                    if arg:
                        self.search_object(arg)
                    else:
                        print("❌ Что или кого именно вы хотите обыскать? (например, 'обыскать труп').")
                elif cmd == "осмотреть":
                    if arg:
                        obj_to_check = arg[ 0 ] if isinstance(arg, list) else arg
                        self.examine_object(obj_to_check)
                    else:
                        print("❌ Что именно вы хотите осмотреть? Укажите предмет.")
                elif cmd == "взять":
                    if arg:
                        item_to_take = arg[ 0 ] if isinstance(arg, list) else arg
                        self.take_item(item_to_take)
                    else:
                        print("❌ Что именно вы хотите взять?")
                elif cmd == "спросить":
                    if arg and isinstance(arg, list) and len(arg) >= 2:
                        self.interrogate(arg[ 0 ], arg[ 1 ])
                    else:
                        print("❌ Кого и о чем вы хотите спросить? Формат: 'спроси ______ про ______'.")
                elif cmd == "селфи":
                    self.turns += 1
                    if self.current_location == "офис_директора":
                        if "селфи_вайса" in self.inventory:
                            print("🤳 У вас в галерее уже есть шедевральное селфи с мистером Вайсом. Второй дубль он точно не переживёт!")
                        else:
                            self.beep()
                            print("🤳 Вы внезапно подшагиваете к директору, включаете фронтальную камеру смартфона и громко говорите: 'Улыбочку, мистер Вайс, для следственного протокола!'")
                            print("📸 ЩЁЛК! Вспышка ослепляет Вайса — он замирает с широко распахнутым глазом. Отличный крупный план сетчатки получился!")
                            print("👨 Вайс даже не замечает вспышки — он слишком увлечён криком в гарнитуру: '...Да мне плевать на консенсус-прогноз аналитиков! Либо мы к утру закрываем кассовый разрыв через офшорный траст и стабилизируем мультипликатор EBITDA, либо завтра наш холдинг поглотят по цене металлолома!'")
                            self.inventory.add("селфи_вайса")
                    else:
                        print("🤳 Вы делаете суровое детективное селфи в одиночестве. Для эпичного кадра не хватает директора Вайса рядом!")
                elif cmd == "инвентарь":
                    if self.inventory:
                        print("🎒 Инвентарь:")
                        for it in sorted(self.inventory):
                            print(f"  • {self.format_item(it)}")
                    else:
                        print("🎒 Инвентарь: пусто")
                elif cmd == "закат":
                    if (arg and "секретарь" in arg) or any(w in user_input.lower() for w in ["закат", "sunset", "эмили", "секретар"]):
                        self.sunset_with_emily()
                    else:
                        print("🤔 Куда именно вы собрались уехать или скрыться? Если хотите завершить дело и уйти с кем-то — уточните.")
                elif cmd == "обвинить":
                    self.accuse()
                elif cmd == "выход":
                    print("Выход из игры.")
                    self.running = False
            except (KeyboardInterrupt, EOFError):
                print("\nВыход из игры.")
                self.running = False
            except Exception as e:
                print(f"Ошибка парсинга: {e}")

if __name__ == '__main__':
    import traceback, os
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "radov_log.txt")
    try:
        game = DetectiveGame()
        game.play()
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("OK: play() завершился нормально\n")
    except SystemExit as e:
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"SystemExit: {e}\n")
    except BaseException:
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("ВЫЛЕТ:\n" + traceback.format_exc())
    input("\nГотово. Enter...")