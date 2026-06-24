from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from sensors.models import Sensor

User = get_user_model()

class UserModelTests(TestCase):
    def test_create_user_with_role(self):
        user = User.objects.create_user(username='test_engineer', password='password123', role=User.Role.ENGINEER)
        self.assertEqual(user.role, User.Role.ENGINEER)
        self.assertTrue(user.is_engineer_role)
        self.assertFalse(user.is_admin_role)

    def test_default_role_is_viewer(self):
        user = User.objects.create_user(username='test_default', password='password123')
        self.assertEqual(user.role, User.Role.VIEWER)
        self.assertTrue(user.is_viewer_role)
        self.assertFalse(user.is_engineer_role)


class SecurityAndAPIPermissionTests(APITestCase):
    def setUp(self):
        # Create different role users
        self.admin_user = User.objects.create_user(username='admin', password='password123', role=User.Role.ADMIN)
        self.engineer_user = User.objects.create_user(username='engineer', password='password123', role=User.Role.ENGINEER)
        self.viewer_user = User.objects.create_user(username='viewer', password='password123', role=User.Role.VIEWER)
        
        # Create a sample sensor
        self.sensor = Sensor.objects.create(
            sensor_id='BF_TEMP_01',
            name='Tuyere Temperature 1',
            type=Sensor.Type.TEMPERATURE,
            unit='°C',
            location='Blast Furnace'
        )
        
        self.list_url = reverse('sensor-list')

    def test_anonymous_cannot_access_sensor_list(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_can_list_sensors_but_not_create(self):
        self.client.force_authenticate(user=self.viewer_user)
        # Read list should succeed
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        # Create new sensor should be forbidden
        data = {
            'sensor_id': 'BF_PRESS_02',
            'name': 'Cold Blast Pressure 2',
            'type': 'pressure',
            'unit': 'Kg/Cm2'
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_engineer_can_create_sensor(self):
        self.client.force_authenticate(user=self.engineer_user)
        data = {
            'sensor_id': 'BF_PRESS_02',
            'name': 'Cold Blast Pressure 2',
            'type': 'pressure',
            'unit': 'Kg/Cm2'
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Sensor.objects.count(), 2)

    def test_admin_only_can_list_users(self):
        users_url = reverse('user-list')
        
        # Engineers cannot list users
        self.client.force_authenticate(user=self.engineer_user)
        response = self.client.get(users_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Admins can list users
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(users_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
