from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Any, List, Dict
from datetime import datetime

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1)
    organization_name: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_verified: bool
    class Config:
        from_attributes = True

class OrganizationOut(BaseModel):
    id: str
    name: str
    slug: str
    class Config:
        from_attributes = True

class DatasetOut(BaseModel):
    id: str
    name: str
    description: str
    table_name: str
    row_count: int
    column_count: int
    quality_score: float
    profile: dict
    is_demo: bool
    created_at: datetime
    class Config:
        from_attributes = True

class DatasetColumnOut(BaseModel):
    id: str
    name: str
    display_name: str
    data_type: str
    description: str
    business_definition: str
    is_pii: bool
    stats: dict
    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    dataset_id: Optional[str] = None
    organization_id: str

class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    content: str
    trace: List[Dict[str, Any]] = []
    chart: Optional[Dict[str, Any]] = None
    sql: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None

class QueryRequest(BaseModel):
    sql: str
    dataset_id: str
    organization_id: str

class MemoryCreate(BaseModel):
    type: str
    key: str
    value: str
    organization_id: str

class DashboardCreate(BaseModel):
    name: str
    description: str = ""
    organization_id: str
    layout: dict = {}

class AlertCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    dataset_id: str
    organization_id: str
    metric_definition_id: Optional[str] = None
    condition_type: str = Field(description="threshold|percentage_change|anomaly|trend|forecast_deviation")
    condition_config: Dict[str, Any] = Field(default_factory=dict)
    severity: str = Field(default="WARNING", description="INFO|WARNING|CRITICAL")
    frequency: str = Field(default="daily", description="hourly|daily|weekly|manual")
    cooldown_minutes: int = Field(default=60, ge=0)
    status: str = Field(default="ACTIVE", description="ACTIVE|PAUSED|RESOLVED")

class AlertUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    condition_type: Optional[str] = None
    condition_config: Optional[Dict[str, Any]] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    frequency: Optional[str] = None
    cooldown_minutes: Optional[int] = None

class AlertOut(BaseModel):
    id: str
    organization_id: str
    created_by: Optional[str]
    dataset_id: str
    metric_definition_id: Optional[str]
    name: str
    description: str
    condition_type: str
    condition_config: Dict[str, Any]
    severity: str
    status: str
    frequency: str
    cooldown_minutes: int
    last_evaluated_at: Optional[datetime]
    next_run_at: Optional[datetime]
    last_triggered_at: Optional[datetime]
    trigger_count: int
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class AlertEventOut(BaseModel):
    id: str
    alert_id: str
    organization_id: str
    triggered_at: datetime
    severity: str
    status: str
    metric_value: Optional[float]
    baseline_value: Optional[float]
    threshold: Optional[float]
    delta_percent: Optional[float]
    evidence: Dict[str, Any]
    ai_explanation: str
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    class Config:
        from_attributes = True

class SavedAnalysisCreate(BaseModel):
    title: str
    question: str
    dataset_id: Optional[str]
    organization_id: str
    sql: str = ""
    filters: Dict[str, Any] = Field(default_factory=dict)
    chart_spec: Dict[str, Any] = Field(default_factory=dict)
    evidence: Dict[str, Any] = Field(default_factory=dict)
    result: Dict[str, Any] = Field(default_factory=dict)
    conversation_id: Optional[str] = None

class SavedAnalysisOut(BaseModel):
    id: str
    organization_id: str
    created_by: Optional[str]
    dataset_id: Optional[str]
    title: str
    question: str
    sql: str
    filters: Dict[str, Any]
    chart_spec: Dict[str, Any]
    evidence: Dict[str, Any]
    result: Dict[str, Any]
    is_favorite: bool
    view_count: int
    last_run_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class InsightOut(BaseModel):
    id: str
    organization_id: str
    dataset_id: Optional[str]
    alert_event_id: Optional[str]
    title: str
    severity: str
    metric: str
    explanation: str
    evidence: Dict[str, Any]
    chart: Dict[str, Any]
    status: str
    owner_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class CommentCreate(BaseModel):
    target_type: str
    target_id: str
    content: str
    parent_id: Optional[str] = None
    organization_id: str

class CommentOut(BaseModel):
    id: str
    organization_id: str
    created_by: Optional[str]
    target_type: str
    target_id: str
    parent_id: Optional[str]
    content: str
    mentions: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class BriefCreate(BaseModel):
    name: str
    frequency: str = "daily"
    organization_id: str
    config: Dict[str, Any] = Field(default_factory=dict)
