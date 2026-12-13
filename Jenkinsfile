pipeline {
    agent any

    stages {
        stage('Checkout Repository') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                bat '''
                    python -m venv .venv
                    .venv\\Scripts\\python -m pip install --upgrade pip
                    .venv\\Scripts\\pip install -r requirements.txt
                '''
            }
        }

        stage('Syntax Verification') {
            steps {
                bat '.venv\\Scripts\\python -m py_compile main.py test_main.py'
            }
        }

        stage('Run Python Unit Tests') {
            steps {
                bat '.venv\\Scripts\\python -m unittest test_main.py -v'
            }
        }
    }

    post {
        success {
            echo 'Enviche CI/CD Pipeline Passed: All unit tests succeeded.'
        }
        failure {
            echo 'Enviche CI/CD Pipeline Failed: Check unit test output.'
        }
    }
}