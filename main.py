import os
import flet as ft
from data_manager import DataManager


def main(page: ft.Page):
    page.title = "Toma de Lecturas"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window_width = 410
    page.window_height = 780
    page.padding = 0
    page.bgcolor = "#F4F6F9"

    dm = DataManager()

    # Estado de navegación simple
    selected_ruta = {"id": None}
    selected_registro = {"data": None}

    def show_msg(texto: str, error: bool = False):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(texto, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if error else ft.Colors.GREEN_700,
        )
        page.snack_bar.open = True
        page.update()

    # --- HANDLERS ASYNC DE FILEPICKER (Flet 1.x) ---
    async def on_cargar_rutas(_):
        files = await ft.FilePicker().pick_files(allowed_extensions=["txt"])
        if not files:
            return
        try:
            total = dm.load_txt(files[0].path)
            show_msg(f"Se cargaron {total} lecturas correctamente.")
            render_home()
        except Exception as ex:
            show_msg(f"Error al cargar TXT: {ex}", error=True)

    async def on_exportar_txt(_):
        path = await ft.FilePicker().save_file(
            file_name=f"MOD_{dm.data['filename'] or 'lecturas.txt'}",
            allowed_extensions=["txt"],
        )
        if not path:
            return
        try:
            dm.export_txt(path)
            show_msg(f"TXT exportado en: {os.path.basename(path)}")
        except Exception as ex:
            show_msg(f"Error al exportar: {ex}", error=True)

    async def on_agregar_foto(_):
        reg = selected_registro["data"]
        if not reg:
            return
        files = await ft.FilePicker().pick_files(
            file_type=ft.FilePickerFileType.IMAGE,
            allow_multiple=True,
        )
        if not files:
            return
        try:
            for f in files:
                if len(reg["fotos"]) >= 2:
                    show_msg("Límite de 2 fotos alcanzado.", error=True)
                    break
                dm.save_photo_for_registro(reg, f.path)
            show_msg("Foto guardada con el nombre del suministro.")
            render_form(selected_ruta["id"], reg)
        except Exception as ex:
            show_msg(f"Error con la foto: {ex}", error=True)

    # --- VISTAS ---
    def menu_card(icon, label: str, subtitle: str, on_click, color=ft.Colors.BLUE_700):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(icon, size=48, color=color),
                    ft.Text(label, size=18, weight=ft.FontWeight.W_600, color="#1E293B"),
                    ft.Text(subtitle, size=12, color="#64748B", text_align=ft.TextAlign.CENTER),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            padding=24,
            bgcolor=ft.Colors.WHITE,
            border_radius=16,
            ink=True,
            on_click=on_click,
            width=320,
            shadow=ft.BoxShadow(blur_radius=12, color="#14000000", offset=ft.Offset(0, 4)),
        )

    def render_home():
        page.clean()
        page.appbar = ft.AppBar(
            title=ft.Text("Lecturas Eléctricas", weight=ft.FontWeight.W_600),
            center_title=True,
            bgcolor=ft.Colors.WHITE,
            elevation=0,
        )

        def go_gestionar(_):
            if not dm.has_data():
                show_msg("Primero debés cargar un archivo TXT de rutas.", error=True)
                return
            render_rutas()

        estado_txt = (
            f"Archivo cargado: {dm.data['filename']}" if dm.has_data() else "Sin rutas cargadas todavía"
        )

        controls = [
            ft.Container(height=20),
            menu_card(
                ft.Icons.UPLOAD_FILE_ROUNDED,
                "Cargar rutas",
                "Importar archivo .txt desde el dispositivo",
                on_cargar_rutas,
                color=ft.Colors.BLUE_700,
            ),
            ft.Container(height=16),
            menu_card(
                ft.Icons.ROUTE_ROUNDED,
                "Gestionar rutas",
                estado_txt,
                go_gestionar,
                color=ft.Colors.TEAL_700,
            ),
        ]

        if dm.has_data():
            controls.extend(
                [
                    ft.Container(height=24),
                    ft.Button(
                        content="Exportar TXT modificado",
                        icon=ft.Icons.DOWNLOAD_ROUNDED,
                        on_click=on_exportar_txt,
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.BLUE_GREY_800,
                            color=ft.Colors.WHITE,
                            padding=ft.Padding.symmetric(horizontal=24, vertical=14),
                        ),
                    ),
                ]
            )

        page.add(
            ft.Container(
                content=ft.Column(
                    controls,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                alignment=ft.Alignment.CENTER,
                expand=True,
                padding=20,
            )
        )
        page.update()

    def render_rutas():
        page.clean()
        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: render_home()),
            title=ft.Text("Rutas disponibles"),
            bgcolor=ft.Colors.WHITE,
        )

        lista = ft.ListView(spacing=12, padding=16, expand=True)
        for ruta_id in sorted(dm.data["rutas"].keys()):
            items = dm.data["rutas"][ruta_id]
            completados = sum(1 for x in items if x["estado"] == "completado")
            total = len(items)

            def open_ruta(_, r=ruta_id):
                selected_ruta["id"] = r
                render_lecturas(r)

            lista.controls.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.MAP_ROUNDED, size=36, color=ft.Colors.BLUE_700),
                            ft.Column(
                                [
                                    ft.Text(f"Ruta {ruta_id}", size=17, weight=ft.FontWeight.W_600),
                                    ft.Text(f"{completados} / {total} lecturas finalizadas", size=13, color="#64748B"),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#94A3B8"),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=16,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=12,
                    ink=True,
                    on_click=open_ruta,
                )
            )
        page.add(lista)
        page.update()

    def render_lecturas(ruta_id: str):
        page.clean()
        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: render_rutas()),
            title=ft.Text(f"Ruta {ruta_id}"),
            bgcolor=ft.Colors.WHITE,
        )

        todos = dm.data["rutas"].get(ruta_id, [])
        lista = ft.ListView(spacing=10, padding=16, expand=True)

        def poblar_lista(filtro: str = ""):
            lista.controls.clear()
            q = filtro.strip().lower()

            filtrados = []
            for reg in todos:
                if not q:
                    filtrados.append(reg)
                    continue
                nombre = reg.get("nombre", "").lower()
                persona_cuenta = reg.get("persona_cuenta", "").lower()
                cuenta_sum = reg.get("cuenta_suministro", "").lower()
                orden = reg.get("orden_ruta", "").lower()

                if q in nombre or q in persona_cuenta or q in cuenta_sum or q == orden or q in orden:
                    filtrados.append(reg)

            if not filtrados:
                lista.controls.append(
                    ft.Container(
                        content=ft.Text(
                            "No se encontraron resultados.",
                            color="#64748B",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        padding=20,
                        alignment=ft.Alignment.CENTER,
                    )
                )
            else:
                for reg in filtrados:
                    done = reg["estado"] == "completado"

                    def open_form(_, item=reg):
                        selected_registro["data"] = item
                        render_form(ruta_id, item)

                    lista.controls.append(
                        ft.Container(
                            content=ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(
                                                f"#{reg['orden_ruta']} — {reg['direccion']}",
                                                size=14,
                                                weight=ft.FontWeight.W_600,
                                            ),
                                            ft.Text(
                                                f"{reg['nombre']} | Cuenta: {reg['persona_cuenta']} | Sum: {reg['cuenta_suministro']}",
                                                size=12,
                                                color="#64748B",
                                            ),
                                        ],
                                        spacing=2,
                                        expand=True,
                                    ),
                                    ft.Container(
                                        content=ft.Text(
                                            "Hecho" if done else "Pendiente",
                                            size=11,
                                            color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        bgcolor=ft.Colors.GREEN_600 if done else ft.Colors.AMBER_700,
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        border_radius=12,
                                    ),
                                ],
                            ),
                            padding=14,
                            bgcolor=ft.Colors.WHITE,
                            border_radius=12,
                            ink=True,
                            on_click=open_form,
                        )
                    )
            page.update()

        def on_buscar(e):
            poblar_lista(e.control.value)

        def on_limpiar(_):
            tf_buscar.value = ""
            poblar_lista("")

        tf_buscar = ft.TextField(
            hint_text="Buscar por nombre, cuenta u orden...",
            prefix_icon=ft.Icons.SEARCH,
            suffix=ft.IconButton(ft.Icons.CLEAR, on_click=on_limpiar),
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            on_change=on_buscar,
        )

        page.add(
            ft.Column(
                [
                    ft.Container(
                        content=tf_buscar,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                    ),
                    lista,
                ],
                expand=True,
                spacing=0,
            )
        )
        poblar_lista("")

    def render_form(ruta_id: str, reg: dict):
        page.clean()
        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: render_lecturas(ruta_id)),
            title=ft.Text(f"Suministro {reg['cuenta_suministro']}"),
            bgcolor=ft.Colors.WHITE,
        )

        tf_lectura = ft.TextField(
            label="Lectura actual",
            value=reg["lectura_actual"] if reg["lectura_actual"] not in ("0", "0.0") else "",
            keyboard_type=ft.KeyboardType.NUMBER,
            bgcolor=ft.Colors.WHITE,
        )
        tf_lecturista = ft.TextField(
            label="Lecturista (código)",
            value=reg["lecturista"] if reg["lecturista"] != "0" else "",
            keyboard_type=ft.KeyboardType.NUMBER,
            bgcolor=ft.Colors.WHITE,
        )
        tf_obs1 = ft.TextField(
            label="Observación 1",
            value=reg["observ_1"] if reg["observ_1"] != "0" else "",
            bgcolor=ft.Colors.WHITE,
        )
        tf_obs2 = ft.TextField(
            label="Observación 2",
            value=reg["observ_2"] if reg["observ_2"] != "0" else "",
            bgcolor=ft.Colors.WHITE,
        )

        def info_row(label, value):
            return ft.Row(
                [
                    ft.Text(f"{label}:", weight=ft.FontWeight.W_600, size=13, color="#475569"),
                    ft.Text(value, size=13, color="#0F172A", expand=True),
                ]
            )

        fotos_preview = ft.Column(
            [
                ft.Text(f"Fotos adjuntas: {len(reg['fotos'])} / 2", weight=ft.FontWeight.W_600, size=13),
                *[
                    ft.Text(f"• {os.path.basename(p)}", size=12, color=ft.Colors.BLUE_700)
                    for p in reg["fotos"]
                ],
            ],
            spacing=4,
        )

        def on_finalizar(_):
            if not tf_lectura.value.strip():
                show_msg("Ingresá la lectura actual antes de finalizar.", error=True)
                return
            dm.finalizar_lectura(
                ruta_id=ruta_id,
                reg_id=reg["id"],
                lectura_actual=tf_lectura.value.strip(),
                lecturista=tf_lecturista.value.strip() or "0",
                observ_1=tf_obs1.value.strip() or "0",
                observ_2=tf_obs2.value.strip() or "0",
            )
            show_msg("Lectura guardada correctamente.")
            render_lecturas(ruta_id)

        body = ft.ListView(
            padding=16,
            spacing=12,
            expand=True,
            controls=[
                ft.Container(
                    content=ft.Column(
                        [
                            info_row("Titular", reg["nombre"]),
                            info_row("Dirección", reg["direccion"]),
                            info_row("Persona/Cuenta", reg["persona_cuenta"]),
                            info_row("Cuenta/Suministro", reg["cuenta_suministro"]),
                            info_row("Medidor", reg["medidor"]),
                            info_row("Lectura anterior", reg["lectura_anterior"]),
                            info_row("Área/Remesa", reg["area_remesa"]),
                            info_row("Período", f"{reg['mes']}/{reg['anio']}  |  Sucursal: {reg['sucursal']}"),
                        ],
                        spacing=4,
                    ),
                    padding=14,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=12,
                ),
                tf_lectura,
                tf_lecturista,
                tf_obs1,
                tf_obs2,
                ft.Container(
                    content=ft.Column(
                        [
                            fotos_preview,
                            ft.OutlinedButton(
                                content="Elegir foto",
                                icon=ft.Icons.CAMERA_ALT_ROUNDED,
                                disabled=len(reg["fotos"]) >= 2,
                                on_click=on_agregar_foto,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=14,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=12,
                ),
                ft.Button(
                    content="Finalizar lectura",
                    icon=ft.Icons.CHECK_CIRCLE_ROUNDED,
                    on_click=on_finalizar,
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.GREEN_700,
                        color=ft.Colors.WHITE,
                        padding=ft.Padding.symmetric(vertical=16),
                    ),
                ),
            ],
        )
        page.add(body)
        page.update()

    render_home()


if __name__ == "__main__":
    ft.run(main)
