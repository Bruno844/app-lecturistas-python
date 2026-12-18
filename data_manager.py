import os
import json
import shutil
from datetime import datetime
from typing import Dict, List, Any

STATE_FILE = "lecturas_state.json"
PHOTOS_DIR = "fotos_lecturas"


class DataManager:
    def __init__(self, base_dir: str = "."):
        self.base_dir = base_dir
        self.state_path = os.path.join(self.base_dir, STATE_FILE)
        self.photos_dir = os.path.join(self.base_dir, PHOTOS_DIR)
        os.makedirs(self.photos_dir, exist_ok=True)

        self.data: Dict[str, Any] = {
            "headers_line_1": "",
            "headers_line_2": "",
            "filename": "",
            "rutas": {},  # { "8": [ {registro}, ... ] }
        }
        self.load_state()

    def has_data(self) -> bool:
        return bool(self.data.get("rutas"))

    def load_state(self):
        if os.path.exists(self.state_path):
            try:
                with open(self.state_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                pass

    def save_state(self):
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def load_txt(self, file_path: str) -> int:
        """Parsea el archivo TXT separado por tabulaciones y lo guarda como JSON."""
        with open(file_path, "r", encoding="latin-1") as f:
            lines = [line.rstrip("\r\n") for line in f.readlines()]

        if len(lines) < 3:
            raise ValueError("El archivo no tiene el formato esperado (mínimo 2 encabezados + datos).")

        headers_1 = lines[0]
        headers_2 = lines[1]
        rutas: Dict[str, List[Dict[str, Any]]] = {}

        for idx, line in enumerate(lines[2:]):
            if not line.strip():
                continue
            cols = line.split("\t")
            # Aseguramos 40 columnas
            if len(cols) < 40:
                cols.extend([""] * (40 - len(cols)))

            ruta_id = cols[0].strip() or "SIN_RUTA"
            fecha_leida = cols[22].strip()
            lectura_nueva = cols[25].strip()
            estado = "completado" if (fecha_leida and lectura_nueva not in ("", "0", "0.0")) else "pendiente"

            registro = {
                "id": f"{ruta_id}_{idx}",
                "raw": cols,
                "ruta": ruta_id,
                "orden_ruta": cols[1].strip(),
                "nombre": cols[2].strip(),
                "direccion": cols[3].strip(),
                "persona_cuenta": cols[4].strip(),
                "cuenta_suministro": cols[5].strip(),
                "medidor": cols[6].strip(),
                "lectura_anterior": cols[7].strip(),
                "area_remesa": cols[18].strip(),
                "anio": cols[19].strip(),
                "mes": cols[20].strip(),
                "sucursal": cols[21].strip(),
                # Campos editables
                "fecha_lectura": cols[22].strip(),
                "hora_lectura": cols[23].strip(),
                "lecturista": cols[24].strip(),
                "lectura_actual": cols[25].strip(),
                "observ_1": cols[30].strip(),
                "observ_2": cols[31].strip(),
                # Meta de la app (no va al TXT)
                "estado": estado,
                "fotos": [],
            }
            rutas.setdefault(ruta_id, []).append(registro)

        # Ordenar por ORDEN_RUTA numérico si es posible
        for r_id in rutas:
            rutas[r_id].sort(key=lambda x: int(x["orden_ruta"]) if x["orden_ruta"].isdigit() else 999999)

        self.data = {
            "headers_line_1": headers_1,
            "headers_line_2": headers_2,
            "filename": os.path.basename(file_path),
            "rutas": rutas,
        }
        self.save_state()
        return sum(len(v) for v in rutas.values())

    def save_photo_for_registro(self, registro: Dict[str, Any], src_path: str) -> str:
        """Copia la foto seleccionada con el nombre YYYYMMDD_<CUENTA_SUMINISTRO>_<N>.ext."""
        if len(registro["fotos"]) >= 2:
            raise ValueError("Solo se permiten máximo 2 fotos por lectura.")

        fecha = datetime.now().strftime("%Y%m%d")
        suministro = registro["cuenta_suministro"] or "0"
        numero = len(registro["fotos"]) + 1
        ext = os.path.splitext(src_path)[1].lower() or ".jpg"
        new_name = f"{fecha}_{suministro}_{numero}{ext}"
        dest_path = os.path.join(self.photos_dir, new_name)

        shutil.copy2(src_path, dest_path)
        registro["fotos"].append(dest_path)
        self.save_state()
        return dest_path

    def finalizar_lectura(
        self,
        ruta_id: str,
        reg_id: str,
        lectura_actual: str,
        lecturista: str,
        # observ_1: str,
        # observ_2: str,
    ):
        for reg in self.data["rutas"].get(ruta_id, []):
            if reg["id"] == reg_id:
                now = datetime.now()
                fecha_str = f"{now.day}/{now.month}/{now.year}"
                hora_str = now.strftime("%H:%M:%S")

                reg["fecha_lectura"] = fecha_str
                reg["hora_lectura"] = hora_str
                reg["lecturista"] = lecturista
                reg["lectura_actual"] = lectura_actual
                # reg["observ_1"] = observ_1
                # reg["observ_2"] = observ_2
                reg["estado"] = "completado"

                # Sincronizamos las columnas exactas del TXT (0-indexed)
                raw = reg["raw"]
                raw[22] = fecha_str
                raw[23] = hora_str
                raw[24] = lecturista
                raw[25] = lectura_actual
                # raw[30] = observ_1
                # raw[31] = observ_2
                break

        self.save_state()

    def export_txt(self, output_path: str):
        """Genera el TXT modificado manteniendo las 2 filas de encabezado y las 40 columnas."""
        lines = [self.data["headers_line_1"], self.data["headers_line_2"]]
        for ruta_id in sorted(self.data["rutas"].keys()):
            for reg in self.data["rutas"][ruta_id]:
                lines.append("\t".join(reg["raw"]))

        with open(output_path, "w", encoding="latin-1", newline="\r\n") as f:
            f.write("\n".join(lines) + "\n")
