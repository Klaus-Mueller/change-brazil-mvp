from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class Deputy(BaseModel):
    id: int
    nome: str
    sigla_uf: Optional[str] = Field(default=None, alias="siglaUf")
    sigla_partido: Optional[str] = Field(default=None, alias="siglaPartido")
    url_foto: Optional[str] = Field(default=None, alias="urlFoto")


class Supplier(BaseModel):
    id: str
    nome: str


class Expense(BaseModel):
    deputy_id: int
    ano: int
    mes: int
    tipo: str
    valor: float

    supplier_id: str
    supplier_nome: str

    # Raw fields that may be useful for traceability.
    documento: Optional[str] = None
    data_documento: Optional[str] = Field(default=None, alias="dataDocumento")
    descricao: Optional[str] = None
    url_documento: Optional[str] = Field(default=None, alias="urlDocumento")


class Event(BaseModel):
    """
    MVP event model for 'agenda' (participation in Câmara events).
    Stored as a node to enable time-based joins against expenses.
    """

    id: int
    # Best-effort normalized ISO-ish strings from the API (may include timezone).
    data_inicio: Optional[str] = Field(default=None, alias="dataHoraInicio")
    data_fim: Optional[str] = Field(default=None, alias="dataHoraFim")
    descricao: Optional[str] = None
    situacao: Optional[str] = None
    descricao_tipo: Optional[str] = Field(default=None, alias="descricaoTipo")
    local_externo: Optional[str] = Field(default=None, alias="localExterno")
    url_registro: Optional[str] = Field(default=None, alias="urlRegistro")

    # Derived fields used for joining with Expense by period.
    ano: Optional[int] = None
    mes: Optional[int] = None


