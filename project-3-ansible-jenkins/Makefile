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
ECR_REPO ?= twn-demo-ansible
EKS_CLUSTER ?= twn-eks
EKS_NAMESPACE ?= demo
ANSIBLE_INVENTORY ?= ansible/inventory

# Derived values
IMAGE = $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO)
VERSION = $(shell cat $(VERSION_FILE) 2>/dev/null || echo "0.1.0")

init: ## Install dependencies and setup environment
	@echo "Setting up environment..."
	python3 -m venv venv
	. venv/bin/activate && pip install -r app/requirements.txt
	@echo "Environment setup complete"

ansible-install: ## Install Ansible requirements
	@echo "Installing Ansible requirements..."
	python3 scripts/ansible_helper.py \
		--action galaxy-install \
		--requirements ansible/requirements.yml
	@echo "Ansible requirements installed"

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

deploy: ## Deploy using Ansible playbooks
	@echo "Deploying using Ansible..."
	python3 scripts/ansible_helper.py \
		--action playbook \
		--playbook ansible/playbooks/deploy.yml \
		--inventory $(ANSIBLE_INVENTORY) \
		--extra-vars '{"app_version":"$(VERSION)","app_namespace":"$(EKS_NAMESPACE)","image_name":"$(IMAGE)","image_tag":"$(VERSION)","environment":"production"}'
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

# Ansible targets
ansible-run: ## Run Ansible playbooks locally
	@echo "Running Ansible playbooks..."
	python3 scripts/ansible_helper.py \
		--action playbook \
		--playbook ansible/playbooks/site.yml \
		--inventory $(ANSIBLE_INVENTORY) \
		--extra-vars '{"app_version":"$(VERSION)","app_namespace":"$(EKS_NAMESPACE)","aws_region":"$(AWS_REGION)","aws_account_id":"$(AWS_ACCOUNT_ID)"}'

ansible-configure: ## Run configuration playbook
	@echo "Running configuration playbook..."
	python3 scripts/ansible_helper.py \
		--action playbook \
		--playbook ansible/playbooks/configure.yml \
		--inventory $(ANSIBLE_INVENTORY) \
		--extra-vars '{"app_version":"$(VERSION)","app_namespace":"$(EKS_NAMESPACE)","aws_region":"$(AWS_REGION)","aws_account_id":"$(AWS_ACCOUNT_ID)"}'

ansible-deploy: ## Run deployment playbook
	@echo "Running deployment playbook..."
	python3 scripts/ansible_helper.py \
		--action playbook \
		--playbook ansible/playbooks/deploy.yml \
		--inventory $(ANSIBLE_INVENTORY) \
		--extra-vars '{"app_version":"$(VERSION)","app_namespace":"$(EKS_NAMESPACE)","image_name":"$(IMAGE)","image_tag":"$(VERSION)","environment":"production"}'

# Validation targets
validate: ## Validate all configurations
	@echo "Validating configurations..."
	@echo "Checking Dockerfile..."
	docker build -t validate-test ./app --no-cache
	@echo "Checking Ansible playbooks..."
	ansible-playbook --syntax-check ansible/playbooks/site.yml
	ansible-playbook --syntax-check ansible/playbooks/deploy.yml
	ansible-playbook --syntax-check ansible/playbooks/configure.yml
	@echo "Checking Kubernetes manifests..."
	python3 scripts/render_manifests.py \
		--image test-image \
		--tag test-tag \
		--namespace test-namespace \
		--in k8s \
		--out .validate_out
	@echo "Validation completed successfully"
	@rm -rf .validate_out


