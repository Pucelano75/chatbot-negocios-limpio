#!/usr/bin/env bash
# Ejecutar en entorno virtual activado
uvicorn main:app --reload --host 0.0.0.0 --port 8000
