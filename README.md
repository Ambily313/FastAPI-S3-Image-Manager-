# End-to-End FastAPI Cloud Deployment using AWS and GitHub Actions

## Project Overview

This project is a lightweight FastAPI application built to demonstrate end-to-end cloud deployment using AWS EC2, S3, and Docker.

The main objective was to showcase complete CI/CD integration and deployment workflow while working within the AWS Free Tier limits. Since larger projects typically produced Docker images exceeding 2 GB in size, this project was intentionally kept minimal — focusing on functionality and deployment efficiency.

This project effectively validates my ability to design and deploy containerized cloud applications with CI/CD automation through dependency optimization and image minimization, resulting in a lightweight Docker image of approximately 300 MB and demonstrating strong skills in cloud deployment, container optimization, and continuous delivery.

---

## Table of Contents

- [Project Overview](#project-overview)  
- [Part 1: Local Setup](#part-1-local-setup)  
- [Part 2: AWS Setup](#part-2-aws-setup)  
- [Part 3: Docker Hub Setup](#part-3-docker-hub-setup)  
- [Part 4: Manual Deployment on EC2](#part-4-manual-deployment-on-ec2)  
- [Part 5: CI/CD with GitHub Actions](#part-5-cicd-with-github-actions)  
  - [Understanding CI/CD Approaches](#understanding-cicd-approaches)  
  - [Setup Chosen: Self-Hosted Runner (Recommended)](#setup-chosen--self-hosted-runner-recommended)  
  - [Understanding the CI/CD Workflow](#understanding-the-cicd-workflow)  
- [Part 6: Testing Your Application](#part-6-testing-your-application)  
- [Part 7: Useful Commands](#part-7-useful-commands)  
  - [Docker Commands on EC2](#docker-commands-on-ec2)  
  - [AWS CLI Commands](#aws-cli-commands)  
- [Part 8: Troubleshooting](#part-8-troubleshooting)  
- [Part 9: Cleanup (To Avoid Charges)](#part-9-cleanup-to-avoid-charges)  
- [Architecture Overview](#architecture-overview)  
- [Learning Outcome](#learning-outcome)  
- [Project Structure](#project-structure)  
- [License](#license)  


---

## Part 1: Local Setup

### Step 1: Create Project Structure

```bash
mkdir fastapi-s3-project
cd fastapi-s3-project

# Create necessary files
type nul > main.py
type nul > requirements.txt
type nul > Dockerfile
type nul > .env

mkdir -p .github/workflows
```

### Step 2: Copy the Files

Copy the content from the artifacts above into:
- `main.py`
- `requirements.txt`
- `Dockerfile`
- `.github/workflows/deploy.yml`

### Step 3: Create .env File (for local testing)

```bash
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name
```

### Step 4: Build and Test Docker Image Locally

```bash
# Build the Docker image
docker build -t fastapi-s3-app .

# Check image size
docker images fastapi-s3-app

# Run locally with environment variables
docker run -p 8000:8000 \
  -e AWS_ACCESS_KEY_ID=your_key \
  -e AWS_SECRET_ACCESS_KEY=your_secret \
  -e AWS_REGION=us-east-1 \
  -e S3_BUCKET_NAME=your-bucket \
  fastapi-s3-app

# Test the API
curl http://localhost:8000
curl http://localhost:8000/health
```

---

## Part 2: AWS Setup

### Step 1: Create IAM User for S3 Access

1. Go to AWS Console → IAM → Users → Add User
2. User name: `fastapi-s3-user`
3. Select "Programmatic access"
4. Attach policy: `AmazonS3FullAccess` (or create custom policy)
5. **Save the Access Key ID and Secret Access Key**

### Step 2: Create S3 Bucket

```bash
# Using AWS CLI
aws s3 mb s3://your-unique-bucket-name --region us-east-1

# Or via AWS Console:
# 1. Go to S3 → Create bucket
# 2. Bucket name: your-unique-bucket-name
# 3. Region: us-east-1
# 4. Uncheck "Block all public access" (for public image URLs)
# 5. Create bucket
```

### Step 3: Configure S3 Bucket Policy (for public read)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadGetObject",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::your-bucket-name/*"
    }
  ]
}
```

Apply this in: S3 → Your Bucket → Permissions → Bucket Policy

### Step 4: Launch EC2 Instance

1. **Go to EC2 → Launch Instance**
2. **Name:** fastapi-s3-server
3. **AMI:** Ubuntu Server 22.04 LTS (Free tier eligible)
4. **Instance type:** t2.micro (Free tier)
5. **Key pair:** Create new key pair
   - Name: `fastapi-key`
   - Type: RSA
   - Format: .pem
   - **Download and save the .pem file**
6. **Network settings:**
   - Allow SSH (port 22) from your IP
   - Allow HTTP (port 80) from anywhere
   - Allow Custom TCP (port 8000) from anywhere
7. **Storage:** 8 GB (default free tier)
8. **Launch instance**

### Step 5: Connect to EC2 and Install Docker

```bash
# Set permissions for key file
chmod 400 fastapi-key.pem

# Connect to EC2
ssh -i fastapi-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add ubuntu user to docker group
sudo usermod -aG docker ubuntu

# Logout and login again for group changes to take effect
exit
ssh -i fastapi-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Verify Docker installation
docker --version
```

---

## Part 3: Docker Hub Setup

### Step 1: Create Docker Hub Account

1. Go to https://hub.docker.com/
2. Sign up for a free account
3. Verify your email

### Step 2: Create Repository

1. Login to Docker Hub
2. Click "Create Repository"
3. Name: `fastapi-s3-app`
4. Visibility: Public
5. Create

### Step 3: Push Image to Docker Hub

```bash
# Login to Docker Hub (on your local machine)
docker login

# Tag your image
docker tag fastapi-s3-app YOUR_DOCKERHUB_USERNAME/fastapi-s3-app:latest

# Push to Docker Hub
docker push YOUR_DOCKERHUB_USERNAME/fastapi-s3-app:latest
```

---

## Part 4: Manual Deployment on EC2

### Connect and Deploy

```bash
# SSH into EC2
ssh -i fastapi-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Pull the Docker image
docker pull YOUR_DOCKERHUB_USERNAME/fastapi-s3-app:latest

# Run the container
docker run -d \
  --name fastapi-s3-app \
  -p 8000:8000 \
  -e AWS_ACCESS_KEY_ID=your_access_key \
  -e AWS_SECRET_ACCESS_KEY=your_secret_key \
  -e AWS_REGION=us-east-1 \
  -e S3_BUCKET_NAME=your-bucket-name \
  --restart unless-stopped \
  YOUR_DOCKERHUB_USERNAME/fastapi-s3-app:latest

# Check if container is running
docker ps

# Check logs
docker logs fastapi-s3-app

# Test the API
curl http://localhost:8000
```

### Access Your API

- Visit: `http://YOUR_EC2_PUBLIC_IP:8000`
- API docs: `http://YOUR_EC2_PUBLIC_IP:8000/docs`

---

## Part 5: CI/CD with GitHub Actions

### Understanding CI/CD Approaches

There are two main ways to set up CI/CD for this project:

#### Option A: Self-Hosted Runner (Recommended for Free Tier)
**Advantages:**
- ✅ Deploys directly on EC2 (no SSH configuration needed)
- ✅ Zero network latency between runner and deployment server
- ✅ Doesn't consume GitHub Actions minutes (stays within free tier)
- ✅ Simplified secrets management (credentials stay on server)
- ✅ Better control over deployment environment

**Disadvantages:**
- ⚠️ Requires runner setup and maintenance on EC2
- ⚠️ Runner must be kept online for deployments

#### Option B: GitHub-Hosted Runner with SSH
**Advantages:**
- ✅ No runner maintenance required
- ✅ Works even when EC2 is temporarily stopped
- ✅ Managed by GitHub (automatic updates)

**Disadvantages:**
- ⚠️ Uses GitHub Actions minutes (2000 free per month)
- ⚠️ Requires SSH key management
- ⚠️ Slightly slower due to network latency

---

### Setup Chosen  : Self-Hosted Runner (Recommended)

#### Step 1: Add Self-Hosted Runner to EC2

1. **On GitHub:** Go to your repository → Settings → Actions → Runners → New self-hosted runner

2. **SSH into your EC2:**
```bash
ssh -i fastapi-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

3. **Follow GitHub's commands :**
```bash
# Create a folder for the runner
mkdir actions-runner && cd actions-runner

# Download the latest runner package
curl -o actions-runner-linux-x64-2.311.0.tar.gz -L https://github.com/actions/runner/releases/download/v2.311.0/actions-runner-linux-x64-2.311.0.tar.gz

# Extract the installer
tar xzf ./actions-runner-linux-x64-2.311.0.tar.gz

# Configure the runner
./config.sh --url https://github.com/YOUR_USERNAME/YOUR_REPO --token YOUR_TOKEN

# Install as a service
sudo ./svc.sh install

# Start the service
sudo ./svc.sh start

# Check status
sudo ./svc.sh status
```

4. **Verify runner is online:** Go back to GitHub → Settings → Actions → Runners (you should see it with a green "Idle" status)

#### Step 2: Create GitHub Workflow for Self-Hosted Runner

Create `.github/workflows/deploy.yml`:

```bash

name: Deploy FastAPI S3 Image Manager to EC2

on:
  push:
    branches:
      - main  # Deploys automatically when you push to main

jobs:
  deploy:
    runs-on: self-hosted  # EC2 self-hosted runner

    steps:
      - name: Checkout latest code
        uses: actions/checkout@v4

      - name: Log in to Docker Hub
        run: |
          echo "${{ secrets.DOCKER_PASSWORD }}" | docker login -u "${{ secrets.DOCKER_USERNAME }}" --password-stdin

      - name: Build Docker image
        run: |
          docker build -t ${{ secrets.DOCKER_USERNAME }}/fastapi-s3-app:latest .

      - name: Push Docker image to Docker Hub
        run: |
          docker push ${{ secrets.DOCKER_USERNAME }}/fastapi-s3-app:latest

      - name: Cleanup old containers and dangling images
        run: |
          # Stop and remove container if exists
          if [ $(docker ps -aq --filter "name=fastapi-s3-app") ]; then
            docker stop fastapi-s3-app
            docker rm fastapi-s3-app
          fi
          # Remove dangling images to free up space
          docker image prune -f

      - name: Pull latest Docker image
        run: |
          docker pull ${{ secrets.DOCKER_USERNAME }}/fastapi-s3-app:latest

      - name: Run updated FastAPI container
        run: |
          docker run -d \
            --name fastapi-s3-app \
            -p 8000:8000 \
            -e AWS_ACCESS_KEY_ID="${{ secrets.AWS_ACCESS_KEY_ID }}" \
            -e AWS_SECRET_ACCESS_KEY="${{ secrets.AWS_SECRET_ACCESS_KEY }}" \
            -e AWS_REGION="${{ secrets.AWS_REGION }}" \
            -e S3_BUCKET_NAME="${{ secrets.S3_BUCKET_NAME }}" \
            --restart unless-stopped \
            ${{ secrets.DOCKER_USERNAME }}/fastapi-s3-app:latest

      - name: ✅ Health check
        run: |
          sleep 5
          curl -f http://localhost:8000/health || (echo "App failed health check!" && exit 1)

```

#### Step 3: Add GitHub Secrets (Self-Hosted)

Go to: Repository → Settings → Secrets and variables → Actions → New repository secret

**Required secrets:**
- `AWS_ACCESS_KEY_ID`: Your AWS access key
- `AWS_SECRET_ACCESS_KEY`: Your AWS secret key
- `AWS_REGION`: `us-east-1`
- `S3_BUCKET_NAME`: Your S3 bucket name

---

**Monitor the deployment:**
1. Go to GitHub → Your Repository → Actions tab
2. Click on the latest workflow run
3. Watch the deployment process in real-time
4. Check for any errors in the logs

#### Step 4: Verify Deployment

```bash
# Test the deployed application
curl http://YOUR_EC2_PUBLIC_IP:8000/health

# Check the API docs
# Open in browser: http://YOUR_EC2_PUBLIC_IP:8000/docs
```

---

### Understanding the CI/CD Workflow

**What happens when you push code:**

1. **Trigger**: Push to main branch or manual workflow dispatch
2. **Checkout**: GitHub Actions pulls your latest code
3. **Build**: Docker image is built with your changes
4. **Stop Old**: Existing container is gracefully stopped
5. **Deploy New**: New container starts with updated code
6. **Health Check**: Verifies the application is running correctly
7. **Cleanup**: Old Docker images are removed to save space

**Deployment time:** Typically 2-5 minutes depending on image size and connection speed

---


## Part 6: Testing Your Application

### Using cURL

```bash
# Health check
curl http://YOUR_EC2_IP:8000/health

# List images
curl http://YOUR_EC2_IP:8000/list

# Upload image
curl -X POST http://YOUR_EC2_IP:8000/upload \
  -F "file=@/path/to/your/image.jpg"

# Delete image
curl -X DELETE http://YOUR_EC2_IP:8000/delete/filename.jpg
```

### Using Web Browser

Visit: `http://YOUR_EC2_IP:8000/docs`

This opens the interactive Swagger UI where you can:
1. Upload images
2. List all images
3. Delete images

---

## Part 7: Useful Commands

### Docker Commands on EC2

```bash
# View running containers
docker ps

# View all containers
docker ps -a

# Stop container
docker stop fastapi-s3-app

# Start container
docker start fastapi-s3-app

# Restart container
docker restart fastapi-s3-app

# View logs
docker logs fastapi-s3-app

# Follow logs in real-time
docker logs -f fastapi-s3-app

# Remove container
docker rm fastapi-s3-app

# Remove image
docker rmi YOUR_DOCKERHUB_USERNAME/fastapi-s3-app:latest

# Clean up unused resources
docker system prune -a
```

### AWS CLI Commands

```bash
# List S3 buckets
aws s3 ls

# List files in bucket
aws s3 ls s3://your-bucket-name

# Delete file from bucket
aws s3 rm s3://your-bucket-name/filename.jpg

# Empty bucket
aws s3 rm s3://your-bucket-name --recursive
```

---

## Part 8: Troubleshooting

### Container Won't Start

```bash
# Check logs
docker logs fastapi-s3-app

# Check if port is already in use
sudo netstat -tulpn | grep 8000

# Restart Docker
sudo systemctl restart docker
```

### Can't Connect to EC2

```bash
# Check security group allows port 8000
# Verify EC2 instance is running
# Check if firewall is blocking
sudo ufw status
```

### S3 Upload Fails

- Verify AWS credentials are correct
- Check IAM user has S3 permissions
- Verify bucket name is correct
- Check bucket region matches AWS_REGION

### GitHub Actions Fails

- Check all secrets are added correctly
- Verify EC2_SSH_KEY has no extra spaces/newlines
- Ensure EC2 security group allows SSH from GitHub IPs
- Check Docker Hub credentials

---

## Part 9: Cleanup (To Avoid Charges)

### Stop EC2 Instance

```bash
# Stop instance (can restart later)
aws ec2 stop-instances --instance-ids YOUR_INSTANCE_ID

# Or terminate (permanent deletion)
aws ec2 terminate-instances --instance-ids YOUR_INSTANCE_ID
```

### Delete S3 Resources

```bash
# Empty bucket
aws s3 rm s3://your-bucket-name --recursive

# Delete bucket
aws s3 rb s3://your-bucket-name
```

### Delete Other Resources

- Delete IAM user: IAM → Users → Delete
- Delete key pair: EC2 → Key Pairs → Delete
- Delete Docker Hub repository (optional)

---
## Architecture Overview

![Architecture Diagram](doc/architecture.png)

The architecture follows a modular design:
- FastAPI backend handles image upload, listing, and deletion
- Amazon S3 is used for scalable object storage
- Docker ensures portability and versioned environments
- GitHub Actions automates continuous integration and deployment to AWS EC2


---

## Learning Outcome
1. ✅ Building optimized Docker images
2. ✅ AWS S3 bucket creation and configuration
3. ✅ EC2 instance setup and management
4. ✅ Manual Docker deployment
5. ✅ CI/CD pipeline with GitHub Actions
6. ✅ Environment variable management
7. ✅ AWS IAM and security basics
8. ✅ Docker container management
9. ✅ Troubleshooting deployment issues

---



## Project Structure

```
FastAPI-S3-Image-Manager_Complete-Cloud-Deployment/
├── .github/
│   └── workflows/
│       └── deploy.yml
├── doc/
│   └── architecture.png
├── .dockerignore
├── .gitignore
├── Dockerfile
├── LICENSE
├── README.md
├── main.py
├── requirements.txt
└── .env

```

---

## License

This project is open source and available under the [MIT License](LICENSE).

