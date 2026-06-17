pipeline {
    agent any

    environment {
        DOCKER_REGISTRY = 'your-aws-account-id.dkr.ecr.us-east-1.amazonaws.com'
        IMAGE_NAME      = 'verificaid-api'
        IMAGE_TAG       = "${env.BUILD_NUMBER}-${env.GIT_COMMIT?.take(7) ?: 'unknown'}"
        AWS_REGION      = 'us-east-1'
        EKS_CLUSTER     = 'verificaid-cluster'
        K8S_NAMESPACE   = 'production'
    }

    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    python -m pip install -r requirements.txt
                    pytest tests/ -v --cov=app --cov-report=xml
                '''
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withSonarQubeEnv('SonarQube') {
                    sh '''
                        sonar-scanner \
                            -Dsonar.projectKey=verificaid-api \
                            -Dsonar.sources=app/ \
                            -Dsonar.tests=tests/ \
                            -Dsonar.python.coverage.reportPaths=coverage.xml
                    '''
                }
            }
        }

        stage('Snyk Security Scan') {
            steps {
                sh '''
                    snyk test --severity-threshold=high || true
                    snyk test --docker ${DOCKER_REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG} \
                        --severity-threshold=high || true
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh """
                    docker build \
                        -t ${DOCKER_REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG} \
                        -t ${DOCKER_REGISTRY}/${IMAGE_NAME}:latest .
                """
            }
        }

        stage('Trivy Scan') {
            steps {
                sh """
                    trivy image --severity HIGH,CRITICAL --exit-code 0 \
                        --format table ${DOCKER_REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG}
                """
            }
        }

        stage('Push to ECR') {
            steps {
                sh """
                    aws ecr get-login-password --region ${AWS_REGION} | \
                        docker login --username AWS --password-stdin ${DOCKER_REGISTRY}
                    docker push ${DOCKER_REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG}
                    docker push ${DOCKER_REGISTRY}/${IMAGE_NAME}:latest
                """
            }
        }

        stage('Deploy to EKS') {
            when { branch 'main' }
            steps {
                sh """
                    aws eks update-kubeconfig --region ${AWS_REGION} --name ${EKS_CLUSTER}
                    kubectl apply -f k8s/ -n ${K8S_NAMESPACE}
                    kubectl rollout status deployment/${IMAGE_NAME} \
                        -n ${K8S_NAMESPACE} --timeout=300s
                """
            }
        }
    }

    post {
        success { echo "Pipeline CD v2 completado. Imagen: ${IMAGE_TAG}" }
        failure { echo 'Pipeline CD falló.' }
        always { sh 'docker system prune -f || true' }
    }
}
