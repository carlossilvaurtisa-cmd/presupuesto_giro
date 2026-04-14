"""
Split-Cost App — Backend API  v2.0
FastAPI + Python  |  Plataforma de Cotización Audiovisual Intra-Empresa

Dependencias:
    pip install fastapi uvicorn[standard]

Ejecución:
    python main.py
    → API en         http://localhost:8000
    → Swagger UI en  http://localhost:8000/docs
"""

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone

# ──────────────────────────────────────────────────────────────────────────────
# APP
# ──────────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Split-Cost App",
    description="Separa Costo Directo de Producción de la Lógica Comercial.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────────────────────────────
# RATE CARD  (Mock DB)  —  Valores en CLP (Pesos Chilenos, ficticios)
#
# Campos por ítem:
#   display_name  → nombre legible en la UI
#   unit_price    → valor unitario en CLP
#   unit          → unidad de medida principal
#   days_label    → etiqueta del 2.º multiplicador (default: "Jornadas")
#   special       → "catering" → el input de Cant. se etiqueta "Personas"
# ──────────────────────────────────────────────────────────────────────────────
RATE_CARD: dict = {

    # ── 1. PRE-PRODUCCIÓN ────────────────────────────────────────────────────
    "Pre_Produccion": {
        "_meta": {"display_name": "Pre-Producción", "icon": "📋", "color": "#9b7de0"},

        "Guion_Adaptacion": {
            "display_name": "Guion Literario / Adaptación",
            "unit_price": 200_000, "unit": "día",
        },
        "Direccion_Tratamiento": {
            "display_name": "Dirección (Tratamiento y Mesa)",
            "unit_price": 350_000, "unit": "día",
        },
        "Productor_Ejecutivo": {
            "display_name": "Productor Ejecutivo",
            "unit_price": 300_000, "unit": "día",
        },
        "Productor_Terreno": {
            "display_name": "Productor de Terreno (Scouting y Gestión)",
            "unit_price": 150_000, "unit": "día",
        },
        "Casting": {
            "display_name": "Casting (Honorarios Director + Estudio)",
            "unit_price": 220_000, "unit": "día",
        },
    },

    # ── 2. EQUIPO HUMANO (CREW) ──────────────────────────────────────────────
    "Crew": {
        "_meta": {"display_name": "Equipo Humano (Crew)", "icon": "🎬", "color": "#0078d4"},

        "Director": {
            "display_name": "Director",
            "unit_price": 500_000, "unit": "día",
        },
        "Asistente_Direccion": {
            "display_name": "Asistente de Dirección (AD)",
            "unit_price": 150_000, "unit": "día",
        },
        "DF": {
            "display_name": "Director de Fotografía (DF)",
            "unit_price": 450_000, "unit": "día",
        },
        "Operador_Camara": {
            "display_name": "Operador de Cámara",
            "unit_price": 200_000, "unit": "día",
        },
        "Foquista_2AC": {
            "display_name": "Foquista (1AC) / Asistente de Cámara (2AC)",
            "unit_price": 180_000, "unit": "día",
        },
        "Gaffer_Electricos": {
            "display_name": "Gaffer y Eléctricos",
            "unit_price": 160_000, "unit": "día",
        },
        "Sonidista": {
            "display_name": "Sonidista",
            "unit_price": 170_000, "unit": "día",
        },
        "Director_Arte_Ambientador": {
            "display_name": "Director de Arte y Ambientador",
            "unit_price": 200_000, "unit": "día",
        },
        "HMU": {
            "display_name": "Maquillaje y Peluquería (HMU)",
            "unit_price": 120_000, "unit": "día",
        },
    },

    # ── 3. EQUIPAMIENTO TÉCNICO (GEAR) ───────────────────────────────────────
    "Gear": {
        "_meta": {"display_name": "Equipamiento Técnico (Gear)", "icon": "📹", "color": "#4ec9a4"},

        "Set_Camara_Principal": {
            "display_name": "Set Cámara Principal (FX6 / RED / ARRI)",
            "unit_price": 350_000, "unit": "día",
        },
        "Set_Opticas": {
            "display_name": "Set de Ópticas (Primes / Zoom)",
            "unit_price": 220_000, "unit": "día",
        },
        "Monitoreo_Transmision": {
            "display_name": "Monitoreo (Dir./Cliente) + Transmisión Inalámbrica",
            "unit_price": 100_000, "unit": "día",
        },
        "Kit_Iluminacion_Grip": {
            "display_name": "Kit Iluminación (HMI / LED / Fresnel) + Grip",
            "unit_price": 280_000, "unit": "día",
        },
        "Kit_Sonido_Directo": {
            "display_name": "Kit Sonido Directo (Mixer, Boom, Lavaliers)",
            "unit_price": 150_000, "unit": "día",
        },
        "Drone": {
            "display_name": "Drone + Piloto (Jornada completa)",
            "unit_price": 400_000, "unit": "día",
        },
        "Gimbal_Ronin_Steadicam": {
            "display_name": "Soporte Especial: Gimbal / Ronin / Steadicam",
            "unit_price": 150_000, "unit": "día",
        },
    },

    # ── 4. ARTE, ESCENOGRAFÍA Y TALENTO ─────────────────────────────────────
    "Arte_Talento": {
        "_meta": {"display_name": "Arte, Escenografía y Talento", "icon": "🎭", "color": "#e8a34f"},

        "Actores": {
            "display_name": "Actores (Principales y Secundarios)",
            "unit_price": 280_000, "unit": "día",
        },
        "Extras": {
            "display_name": "Extras",
            "unit_price": 50_000, "unit": "día",
        },
        "Locucion_Derechos": {
            "display_name": "Locución (Voice Over) + Derechos de Imagen (Buyouts)",
            "unit_price": 200_000, "unit": "sesión",
            "days_label": "Sesiones",
        },
        "Arriendo_Locaciones": {
            "display_name": "Arriendo de Locaciones",
            "unit_price": 650_000, "unit": "día",
        },
        "Permisos_Municipales": {
            "display_name": "Permisos Municipales y Trámites",
            "unit_price": 80_000, "unit": "trámite",
            "days_label": "Trámites",
        },
        "Fondo_Arte_Utileria": {
            "display_name": "Fondo Arte, Utilería y Vestuario (a rendir)",
            "unit_price": 300_000, "unit": "fondo",
            "days_label": "Fondos",
        },
    },

    # ── 5. LOGÍSTICA Y TERRENO ───────────────────────────────────────────────
    "Logistica": {
        "_meta": {"display_name": "Logística y Terreno", "icon": "🚐", "color": "#f14c4c"},

        "Desayuno": {
            "display_name": "Desayuno (por persona)",
            "unit_price": 4_500, "unit": "ración", "special": "catering",
        },
        "Almuerzo": {
            "display_name": "Almuerzo (por persona)",
            "unit_price": 9_000, "unit": "ración", "special": "catering",
        },
        "Craft_Service": {
            "display_name": "Craft Service (por persona)",
            "unit_price": 3_500, "unit": "ración", "special": "catering",
        },
        "Van_Pasajeros": {
            "display_name": "Van de Pasajeros (Jornada + Combustible est.)",
            "unit_price": 160_000, "unit": "día",
        },
        "Camion_Produccion": {
            "display_name": "Camión de Producción",
            "unit_price": 220_000, "unit": "día",
        },
        "Discos_Duros": {
            "display_name": "Discos Duros / Medios de Almacenamiento",
            "unit_price": 45_000, "unit": "unidad",
            "days_label": "Unidades",
        },
    },

    # ── 6. POST-PRODUCCIÓN ───────────────────────────────────────────────────
    "Post_Produccion": {
        "_meta": {"display_name": "Post-Producción", "icon": "🎞️", "color": "#e040fb"},

        "Ingesta_Sync": {
            "display_name": "Ingesta y Sincronización (Proxies)",
            "unit_price": 80_000, "unit": "día",
        },
        "Montaje_Offline": {
            "display_name": "Montaje Offline (Editor)",
            "unit_price": 300_000, "unit": "día",
        },
        "Etalonaje_Color": {
            "display_name": "Etalonaje / Color Grading (Colorista)",
            "unit_price": 380_000, "unit": "día",
        },
        "Post_Sonido": {
            "display_name": "Post-Producción de Sonido (Diseño, Foley, Mezcla)",
            "unit_price": 250_000, "unit": "día",
        },
        "Motion_VFX": {
            "display_name": "Motion Graphics / VFX / Limpieza Digital",
            "unit_price": 550_000, "unit": "día",
        },
        "Masterizacion_Deliveries": {
            "display_name": "Masterización y Deliveries (Formatos finales)",
            "unit_price": 120_000, "unit": "entrega",
            "days_label": "Formatos",
        },
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ──────────────────────────────────────────────────────────────────────────────
class LineItem(BaseModel):
    category: str
    item:     str
    quantity: float = Field(gt=0, description="Unidades (personas para catering, cantidad para el resto)")
    days:     float = Field(gt=0, description="Jornadas / unidades del 2.º multiplicador")


class CalculateRequest(BaseModel):
    project_name:    Optional[str]  = None
    client_name:     Optional[str]  = None
    items:           List[LineItem]
    overhead_pct:    float = Field(default=12.0, ge=0, le=100)
    contingency_pct: float = Field(default=8.0,  ge=0, le=100)
    fee_pct:         float = Field(default=20.0, ge=0, le=100)
    include_iva:     bool  = False


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def serve_frontend():
    """Sirve el frontend (index.html) desde la raíz."""
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


@app.get("/api/health", tags=["Sistema"])
def health():
    return {"status": "ok", "service": "Split-Cost App API", "version": "2.0.0"}


@app.get("/api/rate-card", tags=["Rate Card"])
def get_rate_card():
    """Devuelve el Rate Card completo con metadatos de categoría e ítems."""
    return RATE_CARD


@app.post("/api/calculate", tags=["Cotización"])
def calculate(req: CalculateRequest):
    """
    Calcula el presupuesto completo en dos capas:

    PARTE 1 — Costo Directo de Producción (Hard Costs):
        costo_ítem = cantidad × jornadas × valor_unitario

    PARTE 2 — Capa Comercial (Business Logic):
        overhead     = subtotal × overhead_pct / 100
        imprevistos  = subtotal × contingency_pct / 100
        fee          = (subtotal + overhead + imprevistos) × fee_pct / 100
        neto_total   = subtotal + overhead + imprevistos + fee
        iva          = neto_total × 0.19  (si include_iva = true)
        total        = neto_total + iva
    """
    line_items: list = []
    subtotal: float  = 0.0

    for li in req.items:
        cat_data  = RATE_CARD.get(li.category)
        if cat_data is None:
            raise HTTPException(status_code=400, detail=f"Categoría desconocida: '{li.category}'")
        item_data = cat_data.get(li.item)
        if item_data is None:
            raise HTTPException(status_code=400, detail=f"Ítem desconocido: '{li.category} → {li.item}'")

        cost = li.quantity * li.days * item_data["unit_price"]
        subtotal += cost

        line_items.append({
            "category":     li.category,
            "item":         li.item,
            "display_name": item_data.get("display_name", li.item),
            "quantity":     li.quantity,
            "days":         li.days,
            "unit_price":   item_data["unit_price"],
            "unit":         item_data["unit"],
            "cost":         round(cost, 2),
        })

    # ── Capa Comercial ────────────────────────────────────────
    overhead     = subtotal * (req.overhead_pct    / 100)
    contingency  = subtotal * (req.contingency_pct / 100)
    base_for_fee = subtotal + overhead + contingency
    fee          = base_for_fee * (req.fee_pct / 100)
    neto_total   = base_for_fee + fee
    iva          = neto_total * 0.19 if req.include_iva else 0.0
    total        = neto_total + iva

    return {
        "meta": {
            "project_name": req.project_name,
            "client_name":  req.client_name,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "items_count":  len(line_items),
        },
        "line_items": line_items,
        "summary": {
            "subtotal_produccion": round(subtotal,     2),
            "overhead_pct":        req.overhead_pct,
            "overhead":            round(overhead,     2),
            "contingency_pct":     req.contingency_pct,
            "contingency":         round(contingency,  2),
            "base_for_fee":        round(base_for_fee, 2),
            "fee_pct":             req.fee_pct,
            "fee":                 round(fee,          2),
            "neto_total":          round(neto_total,   2),
            "include_iva":         req.include_iva,
            "iva":                 round(iva,          2),
            "total_licitacion":    round(total,        2),
        },
    }


# ──────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=(port == 8000))
