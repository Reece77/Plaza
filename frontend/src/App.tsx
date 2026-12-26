import { BrowserRouter, Route, Routes } from 'react-router';
import { BooksScreen } from './screens/BooksScreen';
import { CouncilScreen } from './screens/CouncilScreen';
import { HeatScreen } from './screens/HeatScreen';
import { InvestigationsScreen } from './screens/InvestigationsScreen';
import { InfluenceScreen } from './screens/InfluenceScreen'; // PL-M16
import { AutomationScreen } from './screens/AutomationScreen';
import { FamilyScreen } from './screens/FamilyScreen'; // PL-M18
import { LeaderScreen } from './screens/LeaderScreen'; // PL-M18
import { ResearchScreen } from './screens/ResearchScreen';
import { AgencyScreen } from './screens/AgencyScreen';
import { GameLayout } from './screens/GameLayout';
import { MainMenu } from './screens/MainMenu';
import { MarketsScreen } from './screens/MarketsScreen';
import { NewGameScreen } from './screens/NewGameScreen';
import { OrganisationScreen } from './screens/OrganisationScreen';
import { OverviewScreen } from './screens/OverviewScreen';
import { PeopleScreen } from './screens/PeopleScreen';
import { PersonScreen } from './screens/PersonScreen';
import { RecruitmentScreen } from './screens/RecruitmentScreen';
import { SavesScreen } from './screens/SavesScreen';
import { SettingsScreen } from './screens/SettingsScreen';
import { ShipmentsScreen } from './screens/ShipmentsScreen';
import { SitdownsScreen } from './screens/SitdownsScreen';
import { SitesScreen } from './screens/SitesScreen';
import { SupplyChainScreen } from './screens/SupplyChainScreen';
import { TerritoryScreen } from './screens/TerritoryScreen';
import { RivalsScreen } from './screens/RivalsScreen'; // PL-M7a
import { WarScreen } from './screens/WarScreen'; // PL-M7b
import { RivalScreen } from './screens/RivalScreen';
import { NewsScreen } from './screens/NewsScreen';
import { HistoryScreen } from './screens/HistoryScreen';
import { InboxScreen } from './screens/InboxScreen'; // PL-M8
import { HelpLayer } from './components/HelpLayer'; // PL-M9d
import { StatisticsScreen } from './screens/StatisticsScreen';
import { DownfallScreen } from './screens/DownfallScreen';
import { ExitScreen } from './screens/ExitScreen'; // PL-M19
import { LegitimacyScreen } from './screens/LegitimacyScreen';
import { GlossaryScreen } from './screens/GlossaryScreen';
import { AchievementsScreen } from './screens/AchievementsScreen';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<MainMenu />} />
        <Route path="/new" element={<NewGameScreen />} />
        <Route path="/saves" element={<SavesScreen />} />
        <Route path="/settings" element={<SettingsScreen />} />
        <Route path="/glossary" element={<GlossaryScreen />} /> {/* PL-M9d */}
        <Route path="/achievements" element={<AchievementsScreen />} />
        <Route path="/game/:slug" element={<GameLayout />}>
          <Route index element={<OverviewScreen />} />
          <Route path="people" element={<PeopleScreen />} />
          <Route path="people/:personId" element={<PersonScreen />} />
          <Route path="territory" element={<TerritoryScreen />} />
          <Route path="recruitment" element={<RecruitmentScreen />} />
          <Route path="organisation" element={<OrganisationScreen />} />
          <Route path="supply" element={<SupplyChainScreen />} />
          <Route path="sites" element={<SitesScreen />} />
          <Route path="markets" element={<MarketsScreen />} />
          <Route path="books" element={<BooksScreen />} />
          <Route path="shipments" element={<ShipmentsScreen />} />
          <Route path="council" element={<CouncilScreen />} />
          <Route path="heat" element={<HeatScreen />} />
          <Route path="investigations" element={<InvestigationsScreen />} />
          <Route path="agency" element={<AgencyScreen />} />
          <Route path="rivals" element={<RivalsScreen />} />
          <Route path="rivals/:rivalId" element={<RivalScreen />} />
          <Route path="news" element={<NewsScreen />} />
          <Route path="history" element={<HistoryScreen />} />
          <Route path="inbox" element={<InboxScreen />} />
          <Route path="wars/:warId" element={<WarScreen />} />
          <Route path="statistics" element={<StatisticsScreen />} /> {/* PL-M9d */}
          <Route path="automation" element={<AutomationScreen />} /> {/* PL-M17 */}
          <Route path="research" element={<ResearchScreen />} /> {/* PL-M11 */}
          <Route path="influence" element={<InfluenceScreen />} /> {/* PL-M16 */}
          <Route path="leader" element={<LeaderScreen />} /> {/* PL-M18 */}
          <Route path="family" element={<FamilyScreen />} /> {/* PL-M18 */}
          <Route path="legitimacy" element={<LegitimacyScreen />} /> {/* PL-M19 */}
          <Route path="exit" element={<ExitScreen />} />
          <Route path="sitdowns" element={<SitdownsScreen />} /> {/* PL-M15 */}
          <Route path="downfall" element={<DownfallScreen />} />
          <Route path="glossary" element={<GlossaryScreen />} />
          <Route path="achievements" element={<AchievementsScreen />} />
        </Route>
      </Routes>
      <HelpLayer /> {/* PL-M9d: help on every screen, and the achievement toast */}
    </BrowserRouter>
  );
}
