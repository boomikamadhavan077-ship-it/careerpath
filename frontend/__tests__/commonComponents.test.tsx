/// <reference types="jest" />
import React from 'react';
import { render } from '@testing-library/react-native';
import { PaperProvider } from 'react-native-paper';
import { AppButton, CodeBlock, ErrorState, SuccessBanner } from '../src/components/common';
import { lightTheme } from '../src/constants/theme';

function renderWithPaper(ui: React.ReactElement) {
  return render(<PaperProvider theme={lightTheme}>{ui}</PaperProvider>);
}

describe('Common UI components', () => {
  it('renders AppButton with accessible role and label', async () => {
    const { getByRole, getByText } = await renderWithPaper(
      <AppButton onPress={() => undefined}>Save Profile</AppButton>,
    );
    expect(getByText('Save Profile')).toBeTruthy();
    expect(getByRole('button')).toBeTruthy();
  });

  it('renders CodeBlock text accurately', async () => {
    const { getByText } = await renderWithPaper(<CodeBlock>{"print('CareerPath')"}</CodeBlock>);
    expect(getByText("print('CareerPath')")).toBeTruthy();
  });

  it('renders ErrorState and SuccessBanner feedback banners', async () => {
    const { getByText } = await renderWithPaper(
      <>
        <ErrorState message="Network timeout occurred" />
        <SuccessBanner message="Draft saved" />
      </>,
    );
    expect(getByText('Network timeout occurred')).toBeTruthy();
    expect(getByText('Draft saved')).toBeTruthy();
  });
});
