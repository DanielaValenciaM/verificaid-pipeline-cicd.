# VerificaID API v2 — CI/CD + Seguridad + Monitoreo

API de verificación de identidad digital con pipelines CI/CD, integración de seguridad (SonarCloud + Snyk) y monitoreo (Prometheus + Grafana).

## Estructura del repositorio

```
verificaid-pipeline-cicd/
├── .github/workflows/ci.yml       # Pipeline CI con SonarCloud + Snyk
├── app/main.py                    # FastAPI con endpoint /metrics
├── tests/test_main.py             # 12 pruebas automatizadas
├── k8s/deployment.yaml            # Manifiesto Kubernetes
├── monitoring/
│   ├── prometheus/prometheus.yml   # Configuración Prometheus
│   └── grafana/provisioning/      # Datasource + Dashboard auto-provisioned
├── docker-compose.yml             # App + Prometheus + Grafana
├── Dockerfile
├── Jenkinsfile                    # Pipeline CD con SonarQube + Snyk
├── sonar-project.properties       # Configuración SonarCloud
└── README.md
```

## Ejecución local con monitoreo

```bash
# Levantar todo el stack
docker-compose up --build -d

# Verificar servicios
curl http://localhost:8000/health    # API
curl http://localhost:8000/metrics   # Métricas Prometheus
open http://localhost:9090           # Prometheus UI
open http://localhost:3000           # Grafana (admin / verificaid2026)
```

## Generar tráfico para el dashboard

```bash
# Crear verificaciones para generar métricas
for i in {1..20}; do
  curl -s -X POST http://localhost:8000/api/v1/verifications \
    -H "Content-Type: application/json" \
    -d '{"document_type":"national_id","country_code":"CO","client_id":"client-'$i'"}' > /dev/null
done

# Consultar verificaciones
curl http://localhost:8000/api/v1/verifications
```

## Pipeline CI — GitHub Actions

| Etapa | Herramienta | Función |
|-------|-------------|---------|
| Build & Test | pytest + coverage | Tests + reporte cobertura |
| SonarCloud | SonarSource Action | Análisis estático, code smells, deuda técnica |
| Snyk | Snyk Action | Vulnerabilidades en dependencias + imagen Docker |
| Code Quality | Ruff + MyPy | Linting + type checking |
| Docker Build | Docker + Trivy | Build imagen + scan vulnerabilidades + health check |

## Pipeline CD — Jenkins

| Stage | Acción |
|-------|--------|
| Checkout | Clonar repositorio |
| Run Tests | pytest con cobertura |
| SonarQube Analysis | Análisis estático en servidor SonarQube |
| Snyk Security Scan | Escaneo de dependencias y Docker |
| Build Docker Image | Construir imagen con tag versionado |
| Trivy Scan | Escanear imagen antes de publicar |
| Push to ECR | Publicar en Amazon ECR |
| Deploy to EKS | Desplegar en Kubernetes (solo main) |

## Monitoreo — Prometheus + Grafana

**Métricas expuestas por la API:**

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `verificaid_requests_total` | Counter | Total de requests por método/endpoint/status |
| `verificaid_request_duration_seconds` | Histogram | Latencia de requests |
| `verificaid_active_requests` | Gauge | Requests activos en tiempo real |
| `verificaid_verifications_created_total` | Counter | Verificaciones creadas por tipo/país |
| `verificaid_verifications_by_status` | Gauge | Verificaciones por estado |

**Dashboard de Grafana incluye:** Request rate, latencia p95/p50, requests activos, verificaciones creadas, distribución por país, HTTP status codes, tasa de error, y tiempo de respuesta promedio.

## Seguridad

- **SonarCloud**: análisis estático de código, detección de code smells, bugs potenciales y deuda técnica
- **Snyk**: detección de vulnerabilidades en dependencias Python y en la imagen Docker base
- **Trivy**: escaneo de vulnerabilidades en la imagen Docker construida

## Referencias

- Kim, G., Humble, J., Debois, P., Willis, J. y Forsgren, N. (2022). *Manual de DevOps* (2.ª ed.). dpunkt.
- Humble, J., & Farley, D. (2010). *Continuous Delivery*. Addison-Wesley.
- Osipov, C. (2022). *MLOps Engineering at Scale*. Manning Publications.
