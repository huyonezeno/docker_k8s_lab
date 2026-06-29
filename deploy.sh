#!/bin/bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "==> Kiem tra minikube..."
minikube status || { echo "Chay: minikube start"; exit 1; }

echo "==> Bat addon ingress + metrics-server (can cho HPA)..."
minikube addons enable ingress
minikube addons enable metrics-server

echo "==> Build image trong Docker cua minikube..."
eval "$(minikube docker-env)"
docker build -t mobile-store-backend:latest "$ROOT/backend"
docker build -t mobile-store-frontend:latest "$ROOT/frontend"

echo "==> Deploy len K8s..."
kubectl apply -f "$ROOT/k8s/secret.yaml"
kubectl apply -f "$ROOT/k8s/postgres.yaml"
kubectl apply -f "$ROOT/k8s/backend.yaml"
kubectl apply -f "$ROOT/k8s/frontend.yaml"
kubectl apply -f "$ROOT/k8s/ingress.yaml"

echo "==> Doi pod san sang (postgres lan dau co the mat 3-4 phut do pull image + init DB)..."
kubectl rollout status deployment/postgres --timeout=300s
kubectl rollout status deployment/backend --timeout=180s
kubectl rollout status deployment/frontend --timeout=120s

echo ""
echo "=== DEPLOY XONG ==="
echo "Xem pod:  kubectl get pods -l app=mobile-store"
echo "Xem HPA:  kubectl get hpa backend-hpa"
echo ""
echo "Truy cap web (chon 1 trong 2 cach):"
echo "  Cach 1 - Port forward: kubectl port-forward svc/frontend-service 8080:5000"
echo "            Mo trinh duyet: http://localhost:8080"
echo ""
echo "  Cach 2 - Ingress (mo terminal khac chay: minikube tunnel)"
echo "            Mo trinh duyet: http://$(minikube ip)"
