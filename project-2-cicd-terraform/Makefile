.PHONY: help init build push deploy test destroy clean

# Default target
help: ## Show this help message
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# Load environment variables
-include .env
export

# Default values
IMAGE_NAME ?= app
VERSION_FILE ?= VERSION
AWS_REGION ?= us-west-2
AWS_ACCOUNT_ID ?= 123456789012
ECR_REPO ?= twn-demo-tf
EKS_CLUSTER ?= twn-eks-tf
EKS_NAMESPACE ?= demo
TF_WORKSPACE ?= default

# Derived values
IMAGE = $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO)
VERSION = $(shell cat $(VERSION_FILE) 2>/dev/null || echo "0.1.0")

init: ## Install dependencies and setup environment
	@echo "Setting up environment..."
	python3 -m venv venv
	. venv/bin/activate && pip install -r app/requirements.txt
	@echo "Environment setup complete"

build: ## Build Docker image locally
	@echo "Building Docker image: $(IMAGE):$(VERSION)"
	docker build -t $(IMAGE):$(VERSION) -t $(IMAGE):latest ./app
	@echo "Image built successfully"

push: ## Push Docker image to ECR
	@echo "Pushing image to ECR..."
	aws ecr get-login-password --region $(AWS_REGION) | \
		docker login --username AWS --password-stdin $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com
	docker push $(IMAGE):$(VERSION)
	docker push $(IMAGE):latest
	@echo "Image pushed successfully"

deploy: ## Deploy to EKS
	@echo "Deploying to EKS..."
	aws eks update-kubeconfig --name $(EKS_CLUSTER) --region $(AWS_REGION)
	kubectl create namespace $(EKS_NAMESPACE) --dry-run=client -o yaml | kubectl apply -f -
	python3 scripts/render_manifests.py \
		--image $(IMAGE) \
		--tag $(VERSION) \
		--namespace $(EKS_NAMESPACE) \
		--in k8s \
		--out .k8s_out
	kubectl apply -n $(EKS_NAMESPACE) -f .k8s_out
	@echo "Deployment completed"

test: ## Run health checks
	@echo "Running health checks..."
	python3 scripts/health_check.py \
		--namespace $(EKS_NAMESPACE) \
		--deployment app \
		--timeout 120
	@echo "Health checks passed"

destroy: ## Clean up Kubernetes resources
	@echo "Cleaning up Kubernetes resources..."
	kubectl delete namespace $(EKS_NAMESPACE) --ignore-not-found=true
	@echo "Cleanup completed"

clean: ## Clean up local files
	@echo "Cleaning up local files..."
	rm -rf .k8s_out
	rm -rf venv
	docker rmi $(IMAGE):$(VERSION) $(IMAGE):latest 2>/dev/null || true
	@echo "Cleanup completed"

# Development targets
dev: ## Run application locally
	@echo "Running application locally..."
	cd app && python3 app.py

bump-version: ## Bump version (usage: make bump-version TYPE=patch)
	@echo "Bumping version..."
	python3 scripts/bump_version.py $(VERSION_FILE) $(TYPE)
	@echo "Version bumped to: $(shell cat $(VERSION_FILE))"

# Infrastructure targets
infra-init: ## Initialize Terraform
	@echo "Initializing Terraform..."
	python3 scripts/terraform_helper.py \
		--action init \
		--terraform-dir terraform \
		--workspace $(TF_WORKSPACE)

infra-plan: ## Plan Terraform changes
	@echo "Planning Terraform changes..."
	python3 scripts/terraform_helper.py \
		--action plan \
		--terraform-dir terraform \
		--workspace $(TF_WORKSPACE)

infra-apply: ## Apply Terraform changes
	@echo "Applying Terraform changes..."
	python3 scripts/terraform_helper.py \
		--action apply \
		--terraform-dir terraform \
		--workspace $(TF_WORKSPACE) \
		--auto-approve

infra-destroy: ## Destroy Terraform resources
	@echo "Destroying Terraform resources..."
	python3 scripts/terraform_helper.py \
		--action destroy \
		--terraform-dir terraform \
		--workspace $(TF_WORKSPACE) \
		--auto-approve

infra-output: ## Show Terraform outputs
	@echo "Terraform outputs:"
	python3 scripts/terraform_helper.py \
		--action output \
		--terraform-dir terraform

# Validation targets
validate: ## Validate all configurations
	@echo "Validating configurations..."
	@echo "Checking Dockerfile..."
	docker build -t validate-test ./app --no-cache
	@echo "Checking Terraform..."
	python3 scripts/terraform_helper.py \
		--action validate \
		--terraform-dir terraform
	@echo "Checking Kubernetes manifests..."
	python3 scripts/render_manifests.py \
		--image test-image \
		--tag test-tag \
		--namespace test-namespace \
		--in k8s \
		--out .validate_out
	@echo "Validation completed successfully"
	@rm -rf .validate_out


