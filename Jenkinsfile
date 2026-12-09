pipeline {
    agent any

    stages {
        stage('Checkout Repository') {
            steps {
                git branch: 'main', url: 'https://github.com/DefinitelyGabber/Enviche.git'
            }
        }

        stage('Install Dependencies') {
            steps {
                bat 'pip install -r requirements.txt'
            }
        }

        stage('Syntax Verification') {
            steps {
                bat 'python -m py_compile main.py test_main.py'
            }
        }

        stage('Run Python Unit Tests') {
            steps {
                bat 'python -m unittest test_main.py -v'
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