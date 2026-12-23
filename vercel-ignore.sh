#!/bin/bash
# "Ignored Build Step" de Vercel: exit 0 = no construir, exit 1 = construir.
# Solo se construye main (sin vistas previas de ramas): los cambios se juntan en
# la rama proximo-release y salen a main todos juntos cuando se publica.
if [ "$VERCEL_GIT_COMMIT_REF" != "main" ]; then
  echo "Rama '$VERCEL_GIT_COMMIT_REF': sin vista previa (solo se construye main)."
  exit 0
fi
exit 1
