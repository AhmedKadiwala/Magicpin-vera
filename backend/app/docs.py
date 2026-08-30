from backend.app.schemas.api import (
    ContextPushResponse,
    HealthzResponse,
    MetadataResponse,
    ReplyRequest,
    ReplyResponse,
    TickRequest,
    TickResponse,
)
from backend.app.schemas.category import CategoryContext
from backend.app.schemas.customer import CustomerContext
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.trigger import TriggerContext
from pydantic.json_schema import models_json_schema


API_ENDPOINTS = [
    "GET /v1/healthz",
    "GET /v1/metadata",
    "POST /v1/context",
    "POST /v1/tick",
    "POST /v1/reply",
]


def root_response() -> dict:
    return {
        "service": "VERA API",
        "status": "ok",
        "swagger_url": "/docs",
        "openapi_url": "/openapi.json",
        "endpoints": API_ENDPOINTS,
    }


def swagger_ui_html() -> str:
    return """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>VERA API Docs</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
    <style>
      body { margin: 0; background: #fafafa; }
      .swagger-ui .topbar { display: none; }
    </style>
  </head>
  <body>
    <div id="swagger-ui"></div>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script>
      window.addEventListener("load", function () {
        SwaggerUIBundle({
          url: "/openapi.json",
          dom_id: "#swagger-ui",
          deepLinking: true,
          tryItOutEnabled: true,
          persistAuthorization: false
        });
      });
    </script>
  </body>
</html>"""


def openapi_schema() -> dict:
    _, generated = models_json_schema(
        [
            (CategoryContext, "validation"),
            (MerchantContext, "validation"),
            (CustomerContext, "validation"),
            (TriggerContext, "validation"),
            (ContextPushResponse, "validation"),
            (TickRequest, "validation"),
            (TickResponse, "validation"),
            (ReplyRequest, "validation"),
            (ReplyResponse, "validation"),
            (HealthzResponse, "validation"),
            (MetadataResponse, "validation"),
        ],
        ref_template="#/components/schemas/{model}",
    )
    schemas = dict(generated.get("$defs", {}))

    schemas["ContextPushRequest"] = {
        "type": "object",
        "required": ["scope", "context_id", "version", "payload", "delivered_at"],
        "properties": {
            "scope": {
                "type": "string",
                "enum": ["category", "merchant", "customer", "trigger"],
                "description": "Type of context being pushed.",
            },
            "context_id": {
                "type": "string",
                "description": "Stable ID for this context object. For categories this is the category slug.",
            },
            "version": {
                "type": "integer",
                "description": "Monotonically increasing context version. Older versions are rejected.",
            },
            "payload": {
                "description": "Payload matching the selected scope.",
                "oneOf": [
                    {"$ref": "#/components/schemas/CategoryContext"},
                    {"$ref": "#/components/schemas/MerchantContext"},
                    {"$ref": "#/components/schemas/CustomerContext"},
                    {"$ref": "#/components/schemas/TriggerContext"},
                ],
            },
            "delivered_at": {
                "type": "string",
                "description": "ISO timestamp for when the context was delivered.",
                "example": "2026-08-30T12:00:00Z",
            },
        },
    }

    invalid_json = {
        "description": "Invalid JSON body",
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "accepted": {"type": "boolean", "example": False},
                        "reason": {"type": "string", "example": "invalid_json"},
                        "details": {"type": "string"},
                    },
                },
                "example": {
                    "accepted": False,
                    "reason": "invalid_json",
                    "details": "Expecting value: line 1 column 1 (char 0)",
                },
            }
        },
    }

    not_found = {
        "description": "Route not found",
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "error": {"type": "string", "example": "Not Found"},
                        "path": {"type": "string", "example": "/unknown"},
                    },
                },
                "example": {"error": "Not Found", "path": "/unknown"},
            }
        },
    }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Magicpin VERA Backend API",
            "version": "1.0.0",
            "description": (
                "OpenAPI documentation for the VERA merchant engagement backend. "
                "Swagger UI uses relative URLs, so Try it out runs against the current deployed host."
            ),
        },
        "servers": [
            {
                "url": "/",
                "description": "Current host",
            }
        ],
        "tags": [
            {"name": "System", "description": "Health and metadata endpoints"},
            {"name": "Context", "description": "Push category, merchant, customer, and trigger context"},
            {"name": "Actions", "description": "Generate proactive tick actions and process replies"},
        ],
        "paths": {
            "/v1/healthz": {
                "get": {
                    "tags": ["System"],
                    "summary": "Health check",
                    "description": "Returns service health, uptime, and loaded context counts.",
                    "responses": {
                        "200": {
                            "description": "Service health response",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/HealthzResponse"},
                                    "example": {
                                        "status": "ok",
                                        "uptime_seconds": 42,
                                        "contexts_loaded": {
                                            "category": 5,
                                            "merchant": 10,
                                            "customer": 15,
                                            "trigger": 25,
                                        },
                                    },
                                }
                            },
                        },
                        "404": not_found,
                    },
                }
            },
            "/v1/metadata": {
                "get": {
                    "tags": ["System"],
                    "summary": "Submission metadata",
                    "description": "Returns team, model, approach, contact, and submission metadata.",
                    "responses": {
                        "200": {
                            "description": "Submission metadata response",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/MetadataResponse"},
                                    "example": {
                                        "team_name": "Vera-Pro-Deepmind",
                                        "team_members": ["Ahmed Kadiwala"],
                                        "model": "cohere/north-mini-code:free",
                                        "approach": "LangGraph orchestrated multi-turn Merchant Engine with Evidence Graph & Fact Pack validation",
                                        "contact_email": "team-vera@example.com",
                                        "version": "1.0.0",
                                        "submitted_at": "2026-08-25T12:00:00Z",
                                    },
                                }
                            },
                        },
                        "404": not_found,
                    },
                }
            },
            "/v1/context": {
                "post": {
                    "tags": ["Context"],
                    "summary": "Push context",
                    "description": (
                        "Stores one context object. Valid scopes are category, merchant, customer, and trigger. "
                        "Merchant context pushes also rebuild the merchant brain."
                    ),
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ContextPushRequest"},
                                "example": {
                                    "scope": "trigger",
                                    "context_id": "trg_018_supply_atorvastatin_recall",
                                    "version": 1,
                                    "payload": {
                                        "id": "trg_018_supply_atorvastatin_recall",
                                        "scope": "merchant",
                                        "kind": "supply_alert",
                                        "source": "external",
                                        "merchant_id": "m_009_apollo_pharmacy_jaipur",
                                        "customer_id": None,
                                        "payload": {
                                            "alert_id": "d_2026W17_atorvastatin_recall",
                                            "molecule": "atorvastatin",
                                            "affected_batches": ["AT2024-1102", "AT2024-1108"],
                                            "manufacturer": "MfrZ",
                                        },
                                        "urgency": 5,
                                        "suppression_key": "alert:atorvastatin:2026-04",
                                        "expires_at": "2026-05-30T00:00:00Z",
                                    },
                                    "delivered_at": "2026-08-30T12:00:00Z",
                                },
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "Context accepted",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ContextPushResponse"},
                                    "example": {
                                        "accepted": True,
                                        "ack_id": "ack_12ab34cd56",
                                        "stored_at": "2026-08-30T12:00:01Z",
                                    },
                                }
                            },
                        },
                        "400": {
                            "description": "Invalid scope, payload, request, or JSON",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ContextPushResponse"},
                                    "examples": {
                                        "invalid_scope": {
                                            "value": {
                                                "accepted": False,
                                                "reason": "invalid_scope",
                                                "details": "Scope foo must be one of ['category', 'merchant', 'customer', 'trigger']",
                                            }
                                        },
                                        "invalid_payload": {
                                            "value": {
                                                "accepted": False,
                                                "reason": "invalid_payload",
                                                "details": "payload validation error",
                                            }
                                        },
                                    },
                                }
                            },
                        },
                        "409": {
                            "description": "Stale context version",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ContextPushResponse"},
                                    "example": {
                                        "accepted": False,
                                        "reason": "stale_version",
                                        "current_version": 2,
                                    },
                                }
                            },
                        },
                        "404": not_found,
                    },
                }
            },
            "/v1/tick": {
                "post": {
                    "tags": ["Actions"],
                    "summary": "Generate proactive actions",
                    "description": "Evaluates available trigger IDs and returns at most the configured number of VERA send actions.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/TickRequest"},
                                "example": {
                                    "now": "2026-08-30T12:00:00Z",
                                    "available_triggers": ["trg_018_supply_atorvastatin_recall"],
                                },
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "Generated action list. On processing errors, the server returns actions as an empty list with an error field.",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "oneOf": [
                                            {"$ref": "#/components/schemas/TickResponse"},
                                            {
                                                "type": "object",
                                                "properties": {
                                                    "actions": {
                                                        "type": "array",
                                                        "items": {},
                                                        "example": [],
                                                    },
                                                    "error": {"type": "string"},
                                                },
                                            },
                                        ]
                                    },
                                    "example": {
                                        "actions": [
                                            {
                                                "conversation_id": "conv_1a2b3c4d",
                                                "merchant_id": "m_009_apollo_pharmacy_jaipur",
                                                "customer_id": None,
                                                "send_as": "vera",
                                                "trigger_id": "trg_018_supply_atorvastatin_recall",
                                                "template_name": "judge_optimized_v1",
                                                "template_params": [],
                                                "body": "Hi Ramesh, pharmacy supply alert: MfrZ atorvastatin batches AT2024-1102, AT2024-1108 need a shelf and counter-stock check today.",
                                                "cta": "reply_yes_to_proceed",
                                                "suppression_key": "alert:atorvastatin:2026-04",
                                                "rationale": "supply_alert opportunity selected at urgency 5",
                                            }
                                        ]
                                    },
                                }
                            },
                        },
                        "400": invalid_json,
                        "404": not_found,
                    },
                }
            },
            "/v1/reply": {
                "post": {
                    "tags": ["Actions"],
                    "summary": "Process a merchant reply",
                    "description": "Classifies the incoming merchant reply and returns whether VERA should send, wait, or end.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ReplyRequest"},
                                "example": {
                                    "conversation_id": "conv_1a2b3c4d",
                                    "merchant_id": "m_009_apollo_pharmacy_jaipur",
                                    "customer_id": None,
                                    "from_role": "merchant",
                                    "message": "Ok lets do it. Whats next?",
                                    "received_at": "2026-08-30T12:05:00Z",
                                    "turn_number": 2,
                                },
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "Reply action. On processing errors, the server safely returns action=end with a rationale.",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ReplyResponse"},
                                    "examples": {
                                        "send": {
                                            "value": {
                                                "action": "send",
                                                "body": "Done — I am preparing the checklist and batch audit copy now.",
                                                "cta": "action_update",
                                                "rationale": "merchant committed to proceed",
                                            }
                                        },
                                        "wait": {
                                            "value": {
                                                "action": "wait",
                                                "wait_seconds": 86400,
                                                "rationale": "merchant asked to follow up tomorrow",
                                            }
                                        },
                                        "end": {
                                            "value": {
                                                "action": "end",
                                                "rationale": "Merchant opted out",
                                            }
                                        },
                                    },
                                }
                            },
                        },
                        "400": invalid_json,
                        "404": not_found,
                    },
                }
            },
        },
        "components": {"schemas": schemas},
    }
