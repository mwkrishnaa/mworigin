import { Route, Routes } from 'react-router-dom'
import { AdminLayout, BrandLayout, CreatorLayout, CustomerOnly, DeveloperLayout, PublicLayout, RequireAuth, RequireSeller, SellerLayout } from './components/Layout'
import Home from './pages/customer/Home'
import Discover from './pages/customer/Discover'
import ProductDetail from './pages/customer/ProductDetail'
import SellerProfile from './pages/customer/SellerProfile'
import CatalogueDetail from './pages/customer/CatalogueDetail'
import Basket from './pages/customer/Basket'
import EnquirySuccess from './pages/customer/EnquirySuccess'
import Auth from './pages/customer/Auth'
import PasswordReset from './pages/customer/PasswordReset'
import Sell from './pages/customer/Sell'
import Apps from './pages/customer/Apps'
import PublicSite from './pages/customer/PublicSite'
import SiteCheckout from './pages/customer/SiteCheckout'
import SiteLogin from './pages/customer/SiteLogin'
import SiteAdmin from './pages/customer/SiteAdmin'
import SiteAccount from './pages/customer/SiteAccount'
import SiteOrderTracking from './pages/customer/SiteOrderTracking'
import { ProductTrustPage, SellerTrustPage, TrustPage } from './pages/customer/Trust'
import AccountProfile from './pages/customer/AccountProfile'
import MyEnquiries from './pages/customer/MyEnquiries'
import MyOrders from './pages/customer/MyOrders'
import ExternalOrderTracking from './pages/customer/ExternalOrderTracking'
import Requirements from './pages/customer/Requirements'
import RequirementDetail from './pages/customer/RequirementDetail'
import CustomerEnquiryDetail from './pages/customer/CustomerEnquiryDetail'
import Saved from './pages/customer/Saved'
import NotFound from './pages/customer/NotFound'
import SellerOnboarding from './pages/seller/Onboarding'
import SellerDashboard from './pages/seller/Dashboard'
import SellerProducts from './pages/seller/Products'
import SellerCatalogues from './pages/seller/Catalogues'
import SellerProductEditor from './pages/seller/ProductEditor'
import SellerEnquiries from './pages/seller/Enquiries'
import SellerEnquiryDetail from './pages/seller/EnquiryDetail'
import SellerRequirements from './pages/seller/Requirements'
import SellerRequirementDetail from './pages/seller/RequirementDetail'
import SellerProfilePage from './pages/seller/Profile'
import SellerVerification from './pages/seller/Verification'
import SellerIntegrations from './pages/seller/Integrations'
import SellerWebsitePage from './pages/seller/Website'
import SellerOrders from './pages/seller/Orders'
import SellerInventory from './pages/seller/Inventory'
import SellerWebsitePreview from './pages/seller/WebsitePreview'
import SellerApps from './pages/seller/Apps'
import SellerAnalytics from './pages/seller/Analytics'
import AdminDashboard from './pages/admin/Dashboard'
import AdminSellers from './pages/admin/Sellers'
import AdminVerifications from './pages/admin/Verifications'
import AdminReports from './pages/admin/Reports'
import AdminModeration from './pages/admin/Moderation'
import AdminApps from './pages/admin/Apps'
import AdminAudit from './pages/admin/Audit'
import AdminCategories from './pages/admin/Categories'
import AdminEnquiries from './pages/admin/Enquiries'
import AdminIntegrations from './pages/admin/Integrations'
import DeveloperApps from './pages/developer/Apps'
import BrandCollaboration from './pages/seller/BrandCollaboration'
import CreatorCollaboration from './pages/customer/CreatorCollaboration'
import AdminCampaigns from './pages/admin/Campaigns'
import AdminAds from './pages/admin/Ads'
import AdminBrands from './pages/admin/Brands'
import AdvertiserAds from './pages/advertising/AdvertiserAds'
import BrandAuth from './pages/brand/Auth'
import BrandTeam from './pages/brand/Team'
import BrandDashboard from './pages/brand/Dashboard'
import BrandOnboarding from './pages/brand/Onboarding'
import CreatorAuth from './pages/creator/Auth'
import CreatorDashboard from './pages/creator/Dashboard'
import CreatorOnboarding from './pages/creator/Onboarding'
import CreatorDiscovery from './pages/customer/CreatorDiscovery'
import CreatorSocialPlatform from './pages/customer/CreatorSocialPlatform'
import CreatorPortfolio from './pages/customer/CreatorPortfolio'
import BrandCreatorDiscovery from './pages/brand/CreatorDiscovery'
import { SellerAiAssistant, SellerCrm, SellerLeads, SellerShipping, SellerUnavailable } from './pages/seller/Crm'
import {
  CampaignManager,
  CampaignWizard,
  StudioAdGroups,
  StudioAudiences,
  StudioCatalog,
  StudioCreativeStudio,
  StudioMediaLibrary,
  StudioPartnerships,
  StudioPlacements,
  StudioPromotions,
  StudioUnavailable,
} from './pages/brand/Studio'
import { AboutPage, AdvertisingPage, ContactPage, GuidePage, HowItWorksPage, PrivacyPage, ResourcesPage, TermsPage } from './pages/customer/PublicInfo'

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<CustomerOnly><Home /></CustomerOnly>} />
        <Route path="about" element={<AboutPage />} />
        <Route path="how-it-works" element={<HowItWorksPage />} />
        <Route path="contact" element={<ContactPage />} />
        <Route path="privacy" element={<PrivacyPage />} />
        <Route path="terms" element={<TermsPage />} />
        <Route path="advertising" element={<AdvertisingPage />} />
        <Route path="resources" element={<ResourcesPage />} />
        <Route path="resources/:slug" element={<GuidePage />} />
        <Route path="discover" element={<CustomerOnly><Discover /></CustomerOnly>} />
        <Route path="products/:id" element={<CustomerOnly><ProductDetail /></CustomerOnly>} />
        <Route path="sellers/:slug" element={<CustomerOnly><SellerProfile /></CustomerOnly>} />
        <Route path="catalogues/:id" element={<CustomerOnly><CatalogueDetail /></CustomerOnly>} />
        <Route path="apps" element={<Apps />} />
        <Route path="basket" element={<CustomerOnly><Basket /></CustomerOnly>} />
        <Route path="enquiry/success" element={<CustomerOnly><EnquirySuccess /></CustomerOnly>} />
        <Route path="sell" element={<CustomerOnly><Sell /></CustomerOnly>} />
        <Route path="auth" element={<Auth />} />
        <Route path="auth/recover" element={<PasswordReset />} />
        <Route path="auth/reset" element={<PasswordReset confirm />} />
        <Route path="brand/login" element={<BrandAuth />} />
        <Route path="brand/register" element={<BrandAuth initialMode="register" />} />
        <Route path="creator/login" element={<CreatorAuth />} />
        <Route path="creator/register" element={<CreatorAuth initialMode="register" />} />
        <Route path="creators" element={<CreatorDiscovery />} />
        <Route path="creators/:id" element={<CreatorPortfolio />} />
        <Route path="account/profile" element={<RequireAuth roles={['customer']}><AccountProfile /></RequireAuth>} />
        <Route path="account/orders" element={<RequireAuth roles={['customer']}><MyOrders /></RequireAuth>} />
        <Route path="account/enquiries" element={<RequireAuth roles={['customer', 'admin']}><MyEnquiries /></RequireAuth>} />
        <Route path="account/enquiries/:id" element={<RequireAuth roles={['customer', 'admin']}><CustomerEnquiryDetail /></RequireAuth>} />
        <Route path="account/requirements" element={<RequireAuth roles={['customer']}><Requirements /></RequireAuth>} />
        <Route path="account/requirements/:id" element={<RequireAuth roles={['customer']}><RequirementDetail /></RequireAuth>} />
        <Route path="account/saved" element={<RequireAuth roles={['customer']}><Saved /></RequireAuth>} />
        <Route path="external-orders" element={<ExternalOrderTracking />} />
        <Route path="external-orders/:code" element={<ExternalOrderTracking />} />
        <Route path="*" element={<NotFound />} />
      </Route>

      <Route path="site/:slug" element={<PublicSite />} />
      <Route path="site/:slug/login" element={<SiteLogin />} />
      <Route path="site/:slug/account" element={<SiteAccount />} />
      <Route path="site/:slug/admin" element={<SiteAdmin />} />
      <Route path="site/:slug/checkout" element={<SiteCheckout />} />
      <Route path="site/:slug/order/:token" element={<SiteOrderTracking />} />
      <Route path="trust/product/:publicId" element={<ProductTrustPage />} />
      <Route path="trust/seller/:slug" element={<SellerTrustPage />} />
      <Route path="trust/:publicId" element={<TrustPage />} />

      <Route path="seller/onboarding" element={<RequireAuth><SellerOnboarding /></RequireAuth>} />
      <Route path="seller" element={<RequireAuth><SellerLayout /></RequireAuth>}>
        <Route element={<RequireSeller />}>
          <Route index element={<SellerDashboard />} />
          <Route path="products" element={<SellerProducts />} />
          <Route path="products/new" element={<SellerProductEditor />} />
          <Route path="products/:id" element={<SellerProductEditor />} />
          <Route path="catalogues" element={<SellerCatalogues />} />
          <Route path="enquiries" element={<SellerEnquiries />} />
          <Route path="enquiries/:id" element={<SellerEnquiryDetail />} />
          <Route path="crm" element={<SellerCrm />} />
          <Route path="leads" element={<SellerLeads />} />
          <Route path="shipping" element={<SellerShipping />} />
          <Route path="marketing" element={<BrandCollaboration />} />
          <Route path="ai" element={<SellerAiAssistant />} />
          <Route path="settings" element={<SellerProfilePage />} />
          <Route path="requirements" element={<SellerRequirements />} />
          <Route path="requirements/:id" element={<SellerRequirementDetail />} />
          <Route path="profile" element={<SellerProfilePage />} />
          <Route path="verification" element={<SellerVerification />} />
          <Route path="orders" element={<SellerOrders />} />
          <Route path="inventory" element={<SellerInventory />} />
          <Route path="website" element={<SellerWebsitePage />} />
          <Route path="website/preview" element={<SellerWebsitePreview />} />
          <Route path="integrations" element={<SellerIntegrations />} />
          <Route path="apps" element={<SellerApps />} />
          <Route path="analytics" element={<SellerAnalytics />} />
          <Route path="ads" element={<AdvertiserAds />} />
          <Route path="brand" element={<BrandCollaboration />} />
        </Route>
      </Route>

      <Route path="brand" element={<RequireAuth roles={['brand', 'seller']}><BrandLayout /></RequireAuth>}>
        <Route index element={<BrandDashboard />} />
        <Route path="dashboard" element={<BrandDashboard />} />
        <Route path="onboarding" element={<BrandOnboarding />} />
        <Route path="campaigns" element={<CampaignManager />} />
        <Route path="campaigns/new" element={<CampaignWizard />} />
        <Route path="ad-groups" element={<StudioAdGroups />} />
        <Route path="ads" element={<AdvertiserAds />} />
        <Route path="creative-studio" element={<StudioCreativeStudio />} />
        <Route path="media-library" element={<StudioMediaLibrary />} />
        <Route path="audiences" element={<StudioAudiences />} />
        <Route path="placements" element={<StudioPlacements />} />
        <Route path="creators" element={<BrandCreatorDiscovery />} />
        <Route path="creators/:id" element={<CreatorPortfolio />} />
        <Route path="partnerships" element={<StudioPartnerships />} />
        <Route path="catalog" element={<StudioCatalog />} />
        <Route path="promotions" element={<StudioPromotions />} />
        <Route path="leads" element={<StudioUnavailable title="Lead center" description="Lead capture and lead-center workflow records are not exposed through a Brand account API." dependency="Lead form, lead record, assignment and follow-up APIs" />} />
        <Route path="shortlists" element={<BrandCollaboration />} />
        <Route path="applications" element={<BrandCollaboration />} />
        <Route path="invitations" element={<BrandCollaboration />} />
        <Route path="collaborations" element={<BrandCollaboration />} />
        <Route path="deliverables" element={<BrandCollaboration />} />
        <Route path="payments" element={<BrandCollaboration />} />
        <Route path="analytics" element={<BrandDashboard />} />
        <Route path="experiments" element={<StudioUnavailable title="Experiments" description="Campaign experiments and ad split tests have no backend experiment model." dependency="Experiment, variant, assignment and statistical result APIs" />} />
        <Route path="billing" element={<StudioUnavailable title="Billing" description="No wallet, transactions, invoices or payment methods are linked to a Brand ad account." dependency="Billing account, transaction, invoice and payment method APIs" />} />
        <Route path="integrations" element={<StudioUnavailable title="Integrations" description="Brand ad-account integrations are not implemented in this workspace." dependency="Connected platform and OAuth integration APIs" />} />
        <Route path="developer" element={<StudioUnavailable title="Developer tools" description="Developer access is separate and no Brand advertising API keys or webhooks are defined." dependency="Advertising API keys, webhooks and developer API documentation" />} />
        <Route path="team" element={<BrandTeam />} />
        <Route path="profile" element={<BrandOnboarding />} />
        <Route path="settings" element={<BrandOnboarding />} />
      </Route>

      <Route path="creator" element={<RequireAuth roles={['creator', 'seller']} loginPath="/creator/login"><CreatorLayout /></RequireAuth>}>
        <Route index element={<CreatorDashboard />} />
        <Route path="dashboard" element={<CreatorDashboard />} />
        <Route path="onboarding" element={<CreatorOnboarding />} />
        <Route path="profile" element={<CreatorOnboarding />} />
        <Route path="social" element={<CreatorSocialPlatform />} />
        <Route path="portfolio" element={<CreatorSocialPlatform />} />
        <Route path="rate-card" element={<CreatorCollaboration />} />
        <Route path="campaigns" element={<CreatorCollaboration />} />
        <Route path="applications" element={<CreatorCollaboration />} />
        <Route path="invitations" element={<CreatorCollaboration />} />
        <Route path="negotiations" element={<CreatorCollaboration />} />
        <Route path="collaborations" element={<CreatorCollaboration />} />
        <Route path="agreements" element={<CreatorCollaboration />} />
        <Route path="deliverables" element={<CreatorCollaboration />} />
        <Route path="earnings" element={<CreatorCollaboration />} />
        <Route path="analytics" element={<CreatorSocialPlatform />} />
        <Route path="settings" element={<CreatorOnboarding />} />
      </Route>

      <Route path="admin" element={<RequireAuth roles={['admin']}><AdminLayout /></RequireAuth>}>
        <Route index element={<AdminDashboard />} />
        <Route path="sellers" element={<AdminSellers />} />
        <Route path="verifications" element={<AdminVerifications />} />
        <Route path="reports" element={<AdminReports />} />
        <Route path="moderation" element={<AdminModeration />} />
        <Route path="campaigns" element={<AdminCampaigns />} />
        <Route path="ads" element={<AdminAds />} />
        <Route path="brands" element={<AdminBrands />} />
        <Route path="apps" element={<AdminApps />} />
        <Route path="categories" element={<AdminCategories />} />
        <Route path="enquiries" element={<AdminEnquiries />} />
        <Route path="integrations" element={<AdminIntegrations />} />
        <Route path="audit" element={<AdminAudit />} />
      </Route>

      <Route path="developer" element={<RequireAuth><DeveloperLayout /></RequireAuth>}>
        <Route index element={<DeveloperApps />} />
        <Route path="apps" element={<DeveloperApps />} />
      </Route>
    </Routes>
  )
}
