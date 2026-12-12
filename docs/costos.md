# Estimación de costos con Infracost

Infracost no está integrado al pipeline por decisión del equipo; se ejecuta de forma manual.

## Cómo estimar producción

Desde la raíz del repositorio, con la CLI de Infracost instalada y autenticada (`infracost auth login`), ejecutar:

```bash
infracost breakdown --path terraform --terraform-var-file=entornos/prod.tfvars