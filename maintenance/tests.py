from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from .models import (
    Asset, AssetCategory, ChecklistTemplate, ChecklistItem,
    ChecklistSubmission, ChecklistResponse, UserProfile
)


def make_user(username, password='testpass123', role='technician', is_staff=False):
    user = User.objects.create_user(username=username, password=password, is_staff=is_staff)
    UserProfile.objects.create(user=user, role=role)
    return user


def make_asset(tag='TEST-001', category=AssetCategory.ELECTRICAL, name='Test Asset'):
    return Asset.objects.create(
        name=name, asset_tag=tag,
        category=category, location='Test Location'
    )


def make_template(category=AssetCategory.ELECTRICAL, created_by=None, title=None):
    title = title or f'{category} Template'
    tmpl = ChecklistTemplate.objects.create(
        title=title, category=category,
        frequency='monthly', created_by=created_by
    )
    for i in range(1, 4):
        ChecklistItem.objects.create(
            template=tmpl, order=i,
            description=f'Check item {i}',
            expected_value='OK', is_critical=(i == 1)
        )
    return tmpl


class AssetModelTest(TestCase):
    def test_asset_creation(self):
        asset = make_asset()
        self.assertEqual(str(asset), '[TEST-001] Test Asset (Electrical Equipment)')
        self.assertTrue(asset.is_active)

    def test_asset_tag_unique(self):
        make_asset(tag='DUP-001')
        with self.assertRaises(Exception):
            make_asset(tag='DUP-001')

    def test_all_categories_exist(self):
        for code, label in AssetCategory.choices:
            a = Asset.objects.create(
                name=label, asset_tag=f'TAG-{code}',
                category=code, location='Loc'
            )
            self.assertEqual(a.get_category_display(), label)


class ChecklistTemplateModelTest(TestCase):
    def setUp(self):
        self.admin = make_user('admin_t', role='admin')

    def test_template_creation(self):
        tmpl = make_template(created_by=self.admin)
        self.assertEqual(tmpl.items.count(), 3)
        self.assertIn('Electrical', str(tmpl))

    def test_checklist_item_critical_flag(self):
        tmpl = make_template(created_by=self.admin)
        critical_items = tmpl.items.filter(is_critical=True)
        self.assertEqual(critical_items.count(), 1)


class ChecklistSubmissionModelTest(TestCase):
    def setUp(self):
        self.user = make_user('tech_t')
        self.asset = make_asset()
        self.template = make_template(created_by=self.user)

    def test_submission_creation(self):
        sub = ChecklistSubmission.objects.create(
            template=self.template,
            asset=self.asset,
            submitted_by=self.user,
            status='draft'
        )
        self.assertEqual(sub.status, 'draft')
        self.assertIsNone(sub.submitted_at)

    def test_submission_submit_method(self):
        sub = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.user, status='draft'
        )
        sub.submit(self.user)
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'submitted')
        self.assertIsNotNone(sub.submitted_at)

    def test_checklist_response_creation(self):
        sub = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.user, status='draft'
        )
        item = self.template.items.first()
        resp = ChecklistResponse.objects.create(
            submission=sub, item=item,
            actual_value='235', is_ok=True
        )
        self.assertTrue(resp.is_ok)
        self.assertIn('OK', str(resp))


class UserProfileModelTest(TestCase):
    def test_is_admin_method(self):
        admin = make_user('a_user', role='admin')
        tech = make_user('t_user', role='technician')
        self.assertTrue(admin.profile.is_admin())
        self.assertFalse(tech.profile.is_admin())


class AuthViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = make_user('viewuser')

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ITC Utility Portal')

    def test_login_with_valid_credentials(self):
        response = self.client.post(reverse('login'), {
            'username': 'viewuser', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_with_invalid_credentials(self):
        response = self.client.post(reverse('login'), {
            'username': 'viewuser', 'password': 'wrongpass'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid')

    def test_dashboard_redirects_unauthenticated(self):
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, '/login/?next=/dashboard/')

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('logout'))
        self.assertRedirects(response, reverse('login'))


class DashboardViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = make_user('dash_user')
        self.client.force_login(self.user)

    def test_dashboard_loads(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')

    def test_dashboard_shows_kpis(self):
        response = self.client.get(reverse('dashboard'))
        self.assertIn('total_assets', response.context)
        self.assertIn('total_submissions', response.context)


class AssetViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = make_user('asset_admin', role='admin')
        self.tech = make_user('asset_tech', role='technician')
        self.asset = make_asset()

    def test_asset_list_authenticated(self):
        self.client.force_login(self.tech)
        response = self.client.get(reverse('asset_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Asset')

    def test_asset_create_admin(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('asset_create'), {
            'name': 'New Asset', 'asset_tag': 'NEW-001',
            'category': 'ELEC', 'location': 'Room 1',
            'description': '', 'is_active': True
        })
        self.assertRedirects(response, reverse('asset_list'))
        self.assertTrue(Asset.objects.filter(asset_tag='NEW-001').exists())

    def test_asset_create_denied_for_technician(self):
        self.client.force_login(self.tech)
        response = self.client.post(reverse('asset_create'), {
            'name': 'Denied Asset', 'asset_tag': 'DENIED-001',
            'category': 'ELEC', 'location': 'Room 1',
            'description': '', 'is_active': True
        })
        self.assertRedirects(response, reverse('asset_list'))
        self.assertFalse(Asset.objects.filter(asset_tag='DENIED-001').exists())

    def test_asset_detail_loads(self):
        self.client.force_login(self.tech)
        response = self.client.get(reverse('asset_detail', kwargs={'pk': self.asset.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.asset.name)

    def test_category_filter(self):
        make_asset(tag='FIRE-T1', category=AssetCategory.FIRE_SAFETY, name='Fire Asset')
        self.client.force_login(self.tech)
        response = self.client.get(reverse('asset_list') + '?category=FIRE')
        self.assertContains(response, 'Fire Asset')
        self.assertNotContains(response, 'Test Asset')


class TemplateViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = make_user('tmpl_admin', role='admin')
        self.tech = make_user('tmpl_tech', role='technician')
        self.template = make_template(created_by=self.admin)

    def test_template_list_loads(self):
        self.client.force_login(self.tech)
        response = self.client.get(reverse('template_list'))
        self.assertEqual(response.status_code, 200)

    def test_template_detail_loads(self):
        self.client.force_login(self.tech)
        response = self.client.get(reverse('template_detail', kwargs={'pk': self.template.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Check item 1')

    def test_add_item_admin(self):
        self.client.force_login(self.admin)
        initial_count = self.template.items.count()
        self.client.post(
            reverse('template_detail', kwargs={'pk': self.template.pk}),
            {'description': 'New check', 'expected_value': 'Pass', 'unit': '', 'is_critical': False}
        )
        self.assertEqual(self.template.items.count(), initial_count + 1)


class SubmissionWorkflowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.tech = make_user('sub_tech')
        self.admin = make_user('sub_admin', role='admin')
        self.asset = make_asset()
        self.template = make_template(created_by=self.admin)

    def test_submission_start(self):
        self.client.force_login(self.tech)
        response = self.client.post(reverse('submission_start'), {
            'asset': self.asset.pk,
            'template': self.template.pk,
        })
        sub = ChecklistSubmission.objects.filter(asset=self.asset).first()
        self.assertIsNotNone(sub)
        self.assertRedirects(response, reverse('submission_fill', kwargs={'pk': sub.pk}))
        self.assertEqual(sub.responses.count(), self.template.items.count())

    def test_submission_fill_and_submit(self):
        self.client.force_login(self.tech)
        sub = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.tech, status='draft'
        )
        for item in self.template.items.all():
            ChecklistResponse.objects.create(submission=sub, item=item)

        form_data = {'notes': 'All good', 'submit': '1'}
        for resp in sub.responses.all():
            form_data[f'is_ok_{resp.pk}'] = 'ok'
            form_data[f'actual_value_{resp.pk}'] = 'nominal'
            form_data[f'note_{resp.pk}'] = ''

        response = self.client.post(
            reverse('submission_fill', kwargs={'pk': sub.pk}), form_data
        )
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'submitted')
        self.assertRedirects(response, reverse('submission_detail', kwargs={'pk': sub.pk}))

    def test_admin_can_review_submission(self):
        sub = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.tech, status='submitted'
        )
        self.client.force_login(self.admin)
        self.client.post(reverse('submission_detail', kwargs={'pk': sub.pk}))
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'reviewed')

    def test_submission_list_technician_sees_own_only(self):
        other_tech = make_user('other_tech')
        sub_own = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.tech, status='submitted'
        )
        sub_other = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=other_tech, status='submitted'
        )
        self.client.force_login(self.tech)
        response = self.client.get(reverse('submission_list'))
        ids = [s.pk for s in response.context['submissions']]
        self.assertIn(sub_own.pk, ids)
        self.assertNotIn(sub_other.pk, ids)


class ExcelExportTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = make_user('exp_admin', role='admin')
        self.asset = make_asset()
        self.template = make_template(created_by=self.admin)
        sub = ChecklistSubmission.objects.create(
            template=self.template, asset=self.asset,
            submitted_by=self.admin, status='submitted'
        )
        for item in self.template.items.all():
            ChecklistResponse.objects.create(
                submission=sub, item=item, actual_value='OK', is_ok=True
            )

    def test_excel_export_returns_xlsx(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('export_excel'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('.xlsx', response['Content-Disposition'])

    def test_excel_export_unauthenticated_redirects(self):
        response = self.client.get(reverse('export_excel'))
        self.assertEqual(response.status_code, 302)


class AnalyticsViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = make_user('ana_admin', role='admin')

    def test_analytics_loads(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('analytics'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('stats', response.context)
        self.assertEqual(len(response.context['stats']), 4)
